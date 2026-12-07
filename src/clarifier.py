import os
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from src.schemas import ClarificationDecision

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options={"api_version": "v1beta"},
)

PRIMARY_MODEL = "gemini-2.5-flash"
FALLBACK_MODEL = "gemini-2.5-flash-lite"


def _call_clarifier_model(prompt: str, system_instruction: str, model_name: str) -> ClarificationDecision:
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=ClarificationDecision,
            temperature=0.0,
        ),
    )
    if response.parsed is not None:
        return response.parsed
    return ClarificationDecision.model_validate_json(response.text)


def check_ambiguity(question: str, schema_summary: str) -> ClarificationDecision:
    system_instruction = (
        "You are a data analytics assistant checking whether a user's SQL question is ambiguous "
        "given the MySQL schema. Mark is_ambiguous=True if the metric, aggregation, time window, "
        "or filtering criteria are unclear or underspecified. Mark is_ambiguous=False if the question "
        "is clear and directly answerable from the schema."
    )
    prompt = f"Database Schema:\n{schema_summary}\n\nUser Question: {question}"

    last_exc = None
    for model_name in (PRIMARY_MODEL, FALLBACK_MODEL):
        for attempt in range(2):
            try:
                return _call_clarifier_model(prompt, system_instruction, model_name)
            except Exception as exc:
                last_exc = exc
                time.sleep(2.0 * (attempt + 1))

    raise last_exc