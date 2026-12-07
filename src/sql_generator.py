import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from src.schemas import SqlGenerationResult
from src.db_runner import execute_read_only_query

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options={"api_version": "v1beta"},
)

PRIMARY_MODEL = "gemini-2.5-flash"
FALLBACK_MODEL = "gemini-2.5-flash-lite"


def _call_gemini_for_sql(prompt: str, system_instruction: str, model_name: str) -> SqlGenerationResult:
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=SqlGenerationResult,
            temperature=0.0,
        ),
    )
    if response.parsed is not None:
        return response.parsed
    return SqlGenerationResult.model_validate_json(response.text)


def generate_sql(question: str, schema_summary: str, error_feedback: str | None = None) -> SqlGenerationResult:
    system_instruction = (
        "You are a careful MySQL data analyst. Generate a single safe read-only SELECT query "
        "that accurately answers the user's question using ONLY the provided schema. "
        "Never use INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, or multiple statements. "
        "Use exact table and column names from the schema."
    )

    prompt = f"Database Schema:\n{schema_summary}\n\nQuestion: {question}"
    if error_feedback:
        prompt += (
            f"\n\nPrevious SQL attempt failed with this error:\n{error_feedback}\n"
            "Fix the SQL query so it executes cleanly in MySQL."
        )

    try:
        return _call_gemini_for_sql(prompt, system_instruction, PRIMARY_MODEL)
    except Exception:
        return _call_gemini_for_sql(prompt, system_instruction, FALLBACK_MODEL)


def run_text_to_sql_with_retry(question: str, schema_summary: str, max_attempts: int = 3) -> dict:
    last_error = None
    last_sql = ""
    last_explanation = ""

    for attempt in range(1, max_attempts + 1):
        sql_obj = generate_sql(question, schema_summary, error_feedback=last_error)
        last_sql = sql_obj.sql_query.strip()
        last_explanation = sql_obj.explanation.strip()

        try:
            rows = execute_read_only_query(last_sql)
            return {
                "success": True,
                "sql_query": last_sql,
                "explanation": last_explanation,
                "rows": rows,
                "attempts": attempt,
                "error": None,
            }
        except Exception as exc:
            last_error = str(exc)

    return {
        "success": False,
        "sql_query": last_sql,
        "explanation": last_explanation,
        "rows": [],
        "attempts": max_attempts,
        "error": last_error,
    }