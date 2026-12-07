import os
import random
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

DB_PATH = BASE_DIR / "demo_store.sqlite"
PRIMARY_MODEL = "gemini-2.5-flash"
FALLBACK_MODEL = "gemini-2.5-flash-lite"


class ClarificationDecision(BaseModel):
    is_ambiguous: bool = Field(default=False)
    clarifying_question: str = Field(default="")
    suggested_options: list[str] = Field(default_factory=list)


class SqlGenerationResult(BaseModel):
    sql_query: str = Field(default="")
    explanation: str = Field(default="")


def get_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
    return genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})


def init_demo_sqlite(db_path: Path) -> None:
    if db_path.exists():
        return

    random.seed(42)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE customers (
            customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            city TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            order_status TEXT NOT NULL,
            total_amount REAL NOT NULL,
            ordered_at TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        );

        CREATE TABLE payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            amount_paid REAL NOT NULL,
            payment_method TEXT NOT NULL,
            payment_status TEXT NOT NULL,
            paid_at TEXT NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(order_id)
        );
        """
    )

    first_names = [
        "Ayesha", "Bilal", "Zainab", "Hamza", "Fatima", "Usman", "Sara", "Ali",
        "Hira", "Omar", "Mariam", "Zeeshan", "Noor", "Tariq", "Mahnoor", "Salman",
    ]
    last_names = [
        "Tariq", "Ahmed", "Raza", "Khan", "Malik", "Sheikh",
        "Siddiqui", "Chaudhry", "Qureshi", "Mirza", "Butt", "Javed",
    ]
    cities = [
        "Lahore", "Karachi", "Islamabad", "Rawalpindi",
        "Faisalabad", "Multan", "Bahawalpur", "Peshawar",
    ]
    statuses = ["completed", "completed", "completed", "completed", "pending", "cancelled"]
    methods = ["card", "bank_transfer", "cash", "wallet"]

    now = datetime.now()
    customers = []
    for i in range(250):
        fn = random.choice(first_names)
        ln = random.choice(last_names)
        created = (now - timedelta(days=random.randint(30, 730))).strftime("%Y-%m-%d %H:%M:%S")
        customers.append(
            (f"{fn} {ln}", f"{fn.lower()}.{ln.lower()}.{i+1}@example.com", random.choice(cities), created)
        )

    cur.executemany(
        "INSERT INTO customers (full_name, email, city, created_at) VALUES (?, ?, ?, ?);",
        customers,
    )

    orders = []
    for _ in range(1500):
        cid = random.randint(1, 250)
        st_val = random.choice(statuses)
        amt = round(random.uniform(1200, 125000), 2)
        ordered = (now - timedelta(days=random.randint(1, 365), hours=random.randint(0, 23))).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        orders.append((cid, st_val, amt, ordered))

    cur.executemany(
        "INSERT INTO orders (customer_id, order_status, total_amount, ordered_at) VALUES (?, ?, ?, ?);",
        orders,
    )

    all_orders = cur.execute("SELECT order_id, order_status, total_amount, ordered_at FROM orders;").fetchall()
    payments = []
    for oid, st_val, amt, ordered in all_orders:
        if st_val == "cancelled":
            continue
        pay_st = "paid" if st_val == "completed" else random.choice(["paid", "failed", "refunded"])
        payments.append((oid, amt, random.choice(methods), pay_st, ordered))

    cur.executemany(
        "INSERT INTO payments (order_id, amount_paid, payment_method, payment_status, paid_at) VALUES (?, ?, ?, ?, ?);",
        payments,
    )
    conn.commit()
    conn.close()


def get_sqlite_schema_summary(db_path: Path) -> str:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    tables = [
        r[0]
        for r in cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
        ).fetchall()
    ]
    lines = []
    for t in tables:
        cols = cur.execute(f"PRAGMA table_info({t});").fetchall()
        col_str = ", ".join(f"{c[1]} ({c[2]})" for c in cols)
        lines.append(f"Table `{t}`: {col_str}")
    conn.close()
    return "\n".join(lines)


def execute_safe_sqlite(db_path: Path, sql_query: str) -> list[dict]:
    cleaned = sql_query.strip().rstrip(";").strip()
    upper = cleaned.upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        raise ValueError("Only read-only SELECT queries are allowed.")
    if ";" in cleaned:
        raise ValueError("Multiple SQL statements are not allowed.")
    forbidden = {
        "INSERT", "UPDATE", "DELETE", "DROP", "ALTER",
        "TRUNCATE", "CREATE", "REPLACE", "ATTACH", "PRAGMA",
    }
    tokens = set(re.findall(r"\b[A-Z_]+\b", upper))
    if tokens & forbidden:
        raise ValueError("Forbidden write or DDL keyword detected.")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(cleaned)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def check_ambiguity_web(question: str, schema_summary: str) -> ClarificationDecision:
    client = get_gemini_client()
    prompt = f"SQLite Schema:\n{schema_summary}\n\nQuestion: {question}"
    sys_inst = (
        "Check if the analytics question is ambiguous (unclear metric, time period, or filter). "
        "Set is_ambiguous=True if underspecified, otherwise False. "
        "Provide 2-4 concise suggested_options when ambiguous."
    )
    for model_name in (PRIMARY_MODEL, FALLBACK_MODEL):
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=sys_inst,
                    response_mime_type="application/json",
                    response_schema=ClarificationDecision,
                    temperature=0.0,
                ),
            )
            return resp.parsed or ClarificationDecision.model_validate_json(resp.text)
        except Exception:
            continue
    return ClarificationDecision(is_ambiguous=False)


def run_sql_with_retry_web(
    question: str,
    schema_summary: str,
    db_path: Path,
    max_attempts: int = 3,
) -> dict:
    client = get_gemini_client()
    sys_inst = (
        "You are a SQLite data analyst. Output a single safe read-only SELECT query "
        "using ONLY the provided schema. Do not use MySQL-only functions like DATE_SUB or DATE_FORMAT; "
        "use standard SQLite date/time functions if needed."
    )
    last_error = None
    last_sql = ""
    last_exp = ""

    for attempt in range(1, max_attempts + 1):
        prompt = f"Schema:\n{schema_summary}\n\nQuestion: {question}"
        if last_error:
            prompt += f"\n\nPrevious SQL failed with error:\n{last_error}\nFix the query."

        sql_obj = None
        for model_name in (PRIMARY_MODEL, FALLBACK_MODEL):
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=sys_inst,
                        response_mime_type="application/json",
                        response_schema=SqlGenerationResult,
                        temperature=0.0,
                    ),
                )
                sql_obj = resp.parsed or SqlGenerationResult.model_validate_json(resp.text)
                break
            except Exception as exc:
                last_error = str(exc)

        if sql_obj is None:
            continue

        last_sql = sql_obj.sql_query.strip()
        last_exp = sql_obj.explanation.strip()

        try:
            rows = execute_safe_sqlite(db_path, last_sql)
            return {
                "success": True,
                "sql": last_sql,
                "explanation": last_exp,
                "rows": rows,
                "attempts": attempt,
            }
        except Exception as exc:
            last_error = str(exc)

    return {
        "success": False,
        "sql": last_sql,
        "explanation": last_exp,
        "rows": [],
        "attempts": max_attempts,
        "error": last_error,
    }


def main():
    st.set_page_config(page_title="Text-to-SQL with Clarification Engine", layout="wide")
    init_demo_sqlite(DB_PATH)
    schema = get_sqlite_schema_summary(DB_PATH)

    st.title("Text-to-SQL with Clarification Engine")
    st.write(
        "Dataset: **250 customers**, **1,500 orders**, and matching **payments** (SQLite sandbox). "
        "Ambiguous questions ask for clarification first; clear questions generate SQL directly."
    )

    with st.sidebar:
        st.header("Query Settings")
        mode = st.radio(
            "Execution Mode",
            ["Clarified Mode", "Baseline Mode (Direct SQL)"],
            help="Clarified Mode checks for ambiguity before generating SQL.",
        )
        max_rows = st.slider(
            "Rows to display",
            min_value=5,
            max_value=200,
            value=25,
            step=5,
            help="Choose how many rows to show in the results table.",
        )
        st.divider()
        st.caption("Sample questions to try:")
        st.markdown(
            "- *Show me best customers* (ambiguous)\n"
            "- *Recent orders* (ambiguous)\n"
            "- *Top 5 cities by completed order revenue* (clear)"
        )

    if "pending_clarification" not in st.session_state:
        st.session_state.pending_clarification = None

    question = st.text_input(
        "1. Enter your question",
        placeholder="e.g., Show me best customers",
    )

    if st.button("Run Question", type="primary") and question.strip():
        st.session_state.pending_clarification = None
        if mode == "Clarified Mode":
            decision = check_ambiguity_web(question.strip(), schema)
            if decision.is_ambiguous:
                st.session_state.pending_clarification = {
                    "original_question": question.strip(),
                    "clarifying_question": decision.clarifying_question,
                    "options": decision.suggested_options,
                }
            else:
                st.session_state.last_result = run_sql_with_retry_web(question.strip(), schema, DB_PATH)
        else:
            st.session_state.last_result = run_sql_with_retry_web(question.strip(), schema, DB_PATH)

    pending = st.session_state.pending_clarification
    if pending:
        st.divider()
        st.subheader("2. Clarification Needed")
        st.warning(pending["clarifying_question"])

        if pending["options"]:
            st.markdown("**Suggested options:**")
            for opt in pending["options"]:
                st.markdown(f"* {opt}")

        reply = st.text_input("Your answer / clarification", key="clarification_reply")
        if st.button("Submit Clarification & Run SQL") and reply.strip():
            resolved = f"{pending['original_question']} (Clarification: {reply.strip()})"
            st.session_state.last_result = run_sql_with_retry_web(resolved, schema, DB_PATH)
            st.session_state.pending_clarification = None
            st.rerun()

    res = st.session_state.get("last_result")
    if res:
        st.divider()
        st.subheader("3. Generated SQL & Results")
        st.code(res["sql"], language="sql")
        st.caption(f"Explanation: {res['explanation']}  |  Attempts: {res['attempts']}")

        if res.get("success"):
            all_rows = res["rows"]
            shown_rows = all_rows[:max_rows]
            st.write(f"Showing **{len(shown_rows)}** of **{len(all_rows)}** total matching row(s).")
            st.dataframe(shown_rows, use_container_width=True)
        else:
            st.error(f"Query failed: {res.get('error')}")


if __name__ == "__main__":
    main()