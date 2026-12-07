# Text-to-SQL with a Clarification Engine

An end-to-end, safety-first **Text-to-SQL analytics system** powered by **Google Gemini (`gemini-2.5-flash` with `gemini-2.5-flash-lite` fallback)**, **Pydantic**, **MySQL / SQLite**, and **Streamlit**.

Instead of blindly guessing when a business question is underspecified (e.g., *"Show me best customers"* or *"Recent orders"*), the system detects ambiguity first, asks targeted clarifying questions with suggested options, and generates validated, read-only SQL queries with a self-healing retry loop.

- **Live Interactive App:** [Launch Streamlit Web App](https://text-to-sql-clarifier-bbbsnp58kymewgn4x5q5md.streamlit.app)
- **Source Repository:** [github.com/DiyaZahra/text-to-sql-clarifier](https://github.com/DiyaZahra/text-to-sql-clarifier)

---

## Why This Project?
Standard Text-to-SQL pipelines often fail silently on real-world business queries because natural language is inherently ambiguous:
- *"Best customers"* could mean highest total spend, most completed orders, or highest average order value.
- *"Recent orders"* could mean the last 7 days, 30 days, or current month.

This project solves that gap by separating **intent clarification** from **SQL generation**, ensuring accurate analytics and full SQL transparency.

---

## Key Features
- **Ambiguity Detection & Clarification Engine:** Evaluates incoming questions against the live database schema using structured Pydantic outputs (`ClarificationDecision`) before generating any SQL.
- **Clarified vs. Baseline Execution Modes:** Compare the clarification-first workflow side-by-side against direct baseline SQL generation.
- **Read-Only SQL Safety Guardrails:** Blocks non-`SELECT` statements, multi-statement injection (`;`), and mutating/DDL keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, `PRAGMA`, `ATTACH`).
- **Self-Healing SQL Retry Loop:** Automatically feeds database execution errors back to the model (up to 3 attempts) to self-correct syntax or schema mismatches.
- **Interactive Web UI & CLI:** Includes both a cloud-deployed **Streamlit** web interface (with bullet-point suggestions, SQL audit view, and dynamic row-limit controls) and a local **MySQL** terminal CLI.

---

## System Architecture

```text
User Question
      │
      ▼
┌──────────────────────────────┐
│  1. Ambiguity Clarifier      │  ──► Schema-aware LLM check (Pydantic JSON)
└──────────────────────────────┘
      │
      ├── Ambiguous ──► Ask Clarifying Question + Suggested Options ──► User Reply
      │                                                                      │
      └── Clear ─────────────────────────────────────────────────────────────┘
                                                                             │
                                                                             ▼
                                                            ┌────────────────────────────────┐
                                                            │  2. SQL Generator & Validator  │
                                                            └────────────────────────────────┘
                                                                             │
                                                                             ▼
                                                            ┌────────────────────────────────┐
                                                            │  3. Safe Read-Only Execution   │
                                                            │     (Auto-Retry up to 3x)      │
                                                            └────────────────────────────────┘
                                                                             │
                                                                             ▼
                                                                  SQL Audit + Results Table