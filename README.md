# Text-to-SQL with a Clarification Engine (MySQL)

An interactive CLI application built with Python, MySQL, Pydantic, and the Google GenAI SDK (`google-genai`) that detects ambiguous natural-language analytics questions, asks clarifying questions before generating SQL, and executes safe read-only `SELECT` queries with automatic error-feedback retries.

## Architecture & Flow

1. **Schema Introspection & Read-Only Guard (`src/db_runner.py`)**: Dynamically reads MySQL tables and column definitions from `store_db` (`customers`, `orders`, `payments`) and enforces read-only query safety (`SELECT` / `WITH` only, blocks write/DDL keywords and multi-statement queries).
2. **Ambiguity Clarification Engine (`src/clarifier.py`, `src/schemas.py`)**: Uses structured Pydantic outputs (`ClarificationDecision`) to detect underspecified metrics, time frames, or filters, asking targeted clarifying questions with suggested options before SQL generation.
3. **SQL Generator + Retry Loop (`src/sql_generator.py`)**: Generates structured SQL (`SqlGenerationResult`) using `gemini-2.5-flash` with fallback to `gemini-2.5-flash-lite` on `v1beta`, passing MySQL execution errors back into the prompt for up to 3 retry attempts.
4. **Interactive CLI & SQL Audit View (`app.py`)**: Supports switching between `mode:clarified` and `mode:baseline`, prints formatted multi-line executed SQL and attempt counts, and renders query results in clean ASCII tables.
5. **Evaluation Harness (`eval/evaluate.py`)**: Benchmarks baseline vs. clarified runs across ambiguous and clear analytics queries.

## Setup & Usage

1. Install dependencies in your virtual environment:
   ```bash
   pip install -r requirements.txt