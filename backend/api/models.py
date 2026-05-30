"""
TimeTravel.db — Pydantic Request/Response Schemas

Defines all the data shapes for API endpoints using Pydantic v2.
FastAPI uses these for:
  1. Request body validation (automatic 422 on bad input)
  2. Response serialization (consistent JSON output)
  3. OpenAPI documentation (auto-generated Swagger UI)
"""

from pydantic import BaseModel, Field
from typing import Optional, Any


# ════════════════════════════════════════════════════════════
# REQUEST SCHEMAS
# ════════════════════════════════════════════════════════════

class TimeParseRequest(BaseModel):
    """POST /parse-time — Convert natural language to ISO timestamp."""
    nl_input: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Natural language time expression (e.g., '3 weeks ago')",
        examples=["3 weeks ago", "yesterday", "last month"],
    )


class QueryPastRequest(BaseModel):
    """POST /query-past — Reconstruct table state at a timestamp."""
    table: str = Field(
        ...,
        min_length=1,
        description="Name of the tracked table",
        examples=["users", "orders"],
    )
    timestamp: str = Field(
        ...,
        description="ISO 8601 timestamp to query at",
        examples=["2024-01-15T10:30:00"],
    )


class DiffRequest(BaseModel):
    """POST /diff — Compare table state between two timestamps."""
    table: str = Field(
        ...,
        min_length=1,
        description="Name of the tracked table",
        examples=["users"],
    )
    from_time: str = Field(
        ...,
        description="ISO 8601 start timestamp",
        examples=["2024-01-01T00:00:00"],
    )
    to_time: str = Field(
        ...,
        description="ISO 8601 end timestamp",
        examples=["2024-02-01T00:00:00"],
    )


# ════════════════════════════════════════════════════════════
# RESPONSE SCHEMAS
# ════════════════════════════════════════════════════════════

class TimeParseResponse(BaseModel):
    """Response from /parse-time."""
    timestamp: str
    input: str
    method: str = Field(description="'ollama' or 'fallback'")


class QueryPastResponse(BaseModel):
    """Response from /query-past."""
    rows: list[dict[str, Any]]
    count: int
    at: str = Field(description="The timestamp that was queried")
    event_count: int = Field(description="Number of events replayed")
    reconstruction_time_ms: float = Field(description="Time taken in ms")


class ModifiedRow(BaseModel):
    """A single modified row in a diff result."""
    before: dict[str, Any]
    after: dict[str, Any]
    changed_fields: list[str]


class DiffResponse(BaseModel):
    """Response from /diff."""
    added: list[dict[str, Any]]
    removed: list[dict[str, Any]]
    modified: list[ModifiedRow]
    unchanged: int
    from_time: str
    to_time: str
    table: str


class HistoryEvent(BaseModel):
    """A single event in a row's history."""
    id: int
    table_name: str
    operation: str
    old_data: Optional[dict[str, Any]] = None
    new_data: Optional[dict[str, Any]] = None
    changed_at: Optional[str] = None
    changed_by: Optional[str] = None


class HistoryResponse(BaseModel):
    """Response from /history/{table}/{row_id}."""
    table: str
    row_id: str
    events: list[HistoryEvent]
    count: int


class HealthResponse(BaseModel):
    """Response from /health."""
    status: str
    db: str
    ollama: str


class ErrorResponse(BaseModel):
    """Standard error response."""
    error: str
    detail: Optional[str] = None
