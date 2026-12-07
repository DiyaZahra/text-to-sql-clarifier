import re
from src.db_runner import get_schema_summary
from src.clarifier import check_ambiguity
from src.sql_generator import run_text_to_sql_with_retry


def format_sql(sql: str) -> str:
    keywords = ["SELECT", "FROM", "WHERE", "GROUP BY", "HAVING", "ORDER BY", "LIMIT", "LEFT JOIN", "INNER JOIN", "JOIN"]
    formatted = sql.strip()
    for kw in keywords:
        formatted = re.sub(rf"\b({kw})\b", r"\n\1", formatted, flags=re.IGNORECASE)
    lines = [line.strip() for line in formatted.splitlines() if line.strip()]
    return "\n  ".join(lines)


def print_rows_table(rows: list[dict]) -> None:
    if not rows:
        print("Result: No rows found.\n")
        return

    headers = list(rows[0].keys())
    str_rows = [[str(row.get(h, "")) for h in headers] for row in rows]

    col_widths = [
        max(len(h), *(len(r[i]) for r in str_rows))
        for i, h in enumerate(headers)
    ]

    def fmt_line(values: list[str]) -> str:
        return " | ".join(val.ljust(col_widths[i]) for i, val in enumerate(values))

    separator = "-+-".join("-" * w for w in col_widths)

    print(f"Results ({len(rows)} row(s)):")
    print(fmt_line(headers))
    print(separator)
    for r in str_rows:
        print(fmt_line(r))
    print()


def main():
    schema = get_schema_summary()
    print("=== Text-to-SQL with Clarification Engine (MySQL) ===")
    print("Commands: 'exit' to quit | 'mode:baseline' or 'mode:clarified'\n")

    mode = "clarified"
    while True:
        user_input = input(f"[{mode}] Ask a question: ").strip()
        if not user_input:
            continue
        if user_input.lower() == "exit":
            break
        if user_input.lower() == "mode:baseline":
            mode = "baseline"
            print("Switched to BASELINE mode (no clarification).\n")
            continue
        if user_input.lower() == "mode:clarified":
            mode = "clarified"
            print("Switched to CLARIFIED mode (with clarification engine).\n")
            continue

        resolved_question = user_input
        if mode == "clarified":
            decision = check_ambiguity(user_input, schema)
            if decision.is_ambiguous:
                print(f"\nClarification needed: {decision.clarifying_question}")
                if decision.suggested_options:
                    for idx, opt in enumerate(decision.suggested_options, 1):
                        print(f"  {idx}. {opt}")
                clarification_reply = input("Your clarification: ").strip()
                resolved_question = f"{user_input} (Clarification: {clarification_reply})"

        outcome = run_text_to_sql_with_retry(resolved_question, schema)
        print("\n--- Executed SQL Query ---")
        print(f"  {format_sql(outcome['sql_query'])}")
        print(f"Logic: {outcome['explanation']} (Attempts: {outcome['attempts']})")
        print("--------------------------")
        if outcome["success"]:
            print_rows_table(outcome["rows"])
        else:
            print(f"Failed after {outcome['attempts']} attempts: {outcome['error']}\n")


if __name__ == "__main__":
    main()