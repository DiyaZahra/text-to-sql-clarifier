from pydantic import BaseModel, Field


class ClarificationDecision(BaseModel):
    is_ambiguous: bool = Field(
        description="True if the user's question has unclear metric, time range, or filter."
    )
    clarifying_question: str = Field(
        default="",
        description="Short question asking the user to clarify ambiguity."
    )
    suggested_options: list[str] = Field(
        default_factory=list,
        description="2 to 4 concise options for the user."
    )


class SqlGenerationResult(BaseModel):
    sql_query: str = Field(
        description="Single safe read-only MySQL SELECT query."
    )
    explanation: str = Field(
        description="Brief 1-2 line explanation of what the SQL query does."
    )