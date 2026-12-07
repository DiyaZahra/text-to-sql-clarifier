import os
import re
from pathlib import Path
import mysql.connector
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

FORBIDDEN_KEYWORDS = {
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER",
    "TRUNCATE", "CREATE", "REPLACE", "GRANT", "REVOKE"
}


def _get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST") or os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT") or os.getenv("DB_PORT", 3306)),
        user=os.getenv("MYSQL_USER") or os.getenv("DB_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD") or os.getenv("DB_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE") or os.getenv("DB_NAME", "store_db"),
    )


def get_schema_summary() -> str:
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("SHOW TABLES;")
    tables = [row[0] for row in cursor.fetchall()]

    lines = []
    for table in tables:
        cursor.execute(f"DESCRIBE `{table}`;")
        cols = cursor.fetchall()
        col_defs = [f"{col[0]} ({col[1]})" for col in cols]
        lines.append(f"Table `{table}`: " + ", ".join(col_defs))

    cursor.close()
    conn.close()
    return "\n".join(lines)


def execute_read_only_query(sql_query: str) -> list[dict]:
    cleaned = sql_query.strip().rstrip(";").strip()
    upper_sql = cleaned.upper()

    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        raise ValueError("Only read-only SELECT queries are allowed.")

    if ";" in cleaned:
        raise ValueError("Multiple SQL statements are not allowed.")

    tokens = set(re.findall(r"\b[A-Z_]+\b", upper_sql))
    if tokens & FORBIDDEN_KEYWORDS:
        raise ValueError("Forbidden write/DDL keyword detected in SQL query.")

    conn = _get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(cleaned)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows