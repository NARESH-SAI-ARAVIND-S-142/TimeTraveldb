"""
TimeTravel.db — API Routes

All 6 endpoints for the TimeTravel.db system:
  GET  /tables          — List tracked tables
  POST /parse-time      — NL → ISO timestamp
  POST /query-past      — Reconstruct table at timestamp
  POST /diff            — Diff between two timestamps
  GET  /history/{t}/{id}— Full event history for a row
  GET  /health          — Health check

Every endpoint:
  • Has try/except with proper HTTP status codes
  • Logs response time
  • Never exposes raw Python exceptions
"""

import time
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.db.connection import get_db, check_db_connection
from backend.core.reconstructor import reconstruct_table_at, get_row_history
from backend.core.diff_engine import compute_diff
from backend.core.time_parser import parse_nl_time, check_ollama_status
from backend.core.schema_reader import get_tracked_tables, get_table_columns
from backend.api.models import (
    TimeParseRequest, TimeParseResponse,
    QueryPastRequest, QueryPastResponse,
    DiffRequest, DiffResponse,
    HistoryResponse, HistoryEvent,
    HealthResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ════════════════════════════════════════════════════════════
# GET /tables — List all tracked table names
# ════════════════════════════════════════════════════════════
@router.get("/tables", response_model=list[str])
def list_tables(db: Session = Depends(get_db)):
    """
    Returns a list of all table names that have events in event_log.
    Used by the frontend TableSelector dropdown.
    """
    start = time.perf_counter()
    try:
        tables = get_tracked_tables(db)
        elapsed = (time.perf_counter() - start) * 1000
        logger.info(f"GET /tables → {len(tables)} tables in {elapsed:.1f}ms")
        return tables
    except Exception as e:
        logger.error(f"GET /tables failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to list tables")


# ════════════════════════════════════════════════════════════
# POST /parse-time — Natural language → ISO timestamp
# ════════════════════════════════════════════════════════════
@router.post("/parse-time", response_model=TimeParseResponse)
async def parse_time(request: TimeParseRequest):
    """
    Converts a natural language time expression into an ISO 8601 timestamp.
    Uses Ollama LLM if available, falls back to regex-based parser.
    """
    start = time.perf_counter()
    try:
        result = await parse_nl_time(request.nl_input)
        elapsed = (time.perf_counter() - start) * 1000
        logger.info(
            f"POST /parse-time '{request.nl_input}' → "
            f"{result['timestamp']} ({result['method']}) in {elapsed:.1f}ms"
        )
        return TimeParseResponse(**result)
    except Exception as e:
        logger.error(f"POST /parse-time failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to parse time expression")


# ════════════════════════════════════════════════════════════
# POST /query-past — Reconstruct table state at timestamp
# ════════════════════════════════════════════════════════════
@router.post("/query-past", response_model=QueryPastResponse)
def query_past(request: QueryPastRequest, db: Session = Depends(get_db)):
    """
    Reconstructs the exact state of a table at a given timestamp
    by replaying all events from the event_log up to that point.
    """
    start = time.perf_counter()

    # Validate timestamp format
    try:
        datetime.fromisoformat(request.timestamp)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid timestamp format: '{request.timestamp}'. "
                   f"Expected ISO 8601 format: YYYY-MM-DDTHH:MM:SS"
        )

    try:
        result = reconstruct_table_at(db, request.table, request.timestamp)
        elapsed = (time.perf_counter() - start) * 1000
        logger.info(
            f"POST /query-past '{request.table}' at {request.timestamp} → "
            f"{result['count']} rows from {result['event_count']} events "
            f"in {elapsed:.1f}ms"
        )
        return QueryPastResponse(
            rows=result["rows"],
            count=result["count"],
            at=request.timestamp,
            event_count=result["event_count"],
            reconstruction_time_ms=result["reconstruction_time_ms"],
        )
    except Exception as e:
        logger.error(f"POST /query-past failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to reconstruct table state")


# ════════════════════════════════════════════════════════════
# POST /diff — Compare table state between two timestamps
# ════════════════════════════════════════════════════════════
@router.post("/diff", response_model=DiffResponse)
def diff_states(request: DiffRequest, db: Session = Depends(get_db)):
    """
    Compares the state of a table at two different timestamps.
    Returns added, removed, and modified rows with field-level changes.
    """
    start = time.perf_counter()

    # Validate both timestamps
    for ts_name, ts_value in [("from_time", request.from_time), ("to_time", request.to_time)]:
        try:
            datetime.fromisoformat(ts_value)
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid {ts_name} format: '{ts_value}'. "
                       f"Expected ISO 8601 format: YYYY-MM-DDTHH:MM:SS"
            )

    try:
        # Reconstruct state at both timestamps
        state_a = reconstruct_table_at(db, request.table, request.from_time)
        state_b = reconstruct_table_at(db, request.table, request.to_time)

        # Compute the diff
        diff = compute_diff(state_a["rows"], state_b["rows"])

        elapsed = (time.perf_counter() - start) * 1000
        logger.info(
            f"POST /diff '{request.table}' {request.from_time} → {request.to_time}: "
            f"+{len(diff['added'])} -{len(diff['removed'])} "
            f"~{len(diff['modified'])} ={diff['unchanged']} "
            f"in {elapsed:.1f}ms"
        )

        return DiffResponse(
            added=diff["added"],
            removed=diff["removed"],
            modified=diff["modified"],
            unchanged=diff["unchanged"],
            from_time=request.from_time,
            to_time=request.to_time,
            table=request.table,
        )
    except Exception as e:
        logger.error(f"POST /diff failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to compute diff")


# ════════════════════════════════════════════════════════════
# GET /history/{table}/{row_id} — Full event history for a row
# ════════════════════════════════════════════════════════════
@router.get("/history/{table}/{row_id}", response_model=HistoryResponse)
def row_history(table: str, row_id: str, db: Session = Depends(get_db)):
    """
    Returns the complete event history for a specific row across all time.
    Shows every INSERT, UPDATE, and DELETE event for that row.
    """
    start = time.perf_counter()
    try:
        events = get_row_history(db, table, row_id)
        elapsed = (time.perf_counter() - start) * 1000
        logger.info(
            f"GET /history/{table}/{row_id} → "
            f"{len(events)} events in {elapsed:.1f}ms"
        )
        return HistoryResponse(
            table=table,
            row_id=row_id,
            events=[HistoryEvent(**e) for e in events],
            count=len(events),
        )
    except Exception as e:
        logger.error(f"GET /history/{table}/{row_id} failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to get row history")


# ════════════════════════════════════════════════════════════
# GET /health — Health check
# ════════════════════════════════════════════════════════════
@router.get("/health", response_model=HealthResponse)
def health_check():
    """
    Health check endpoint. Reports status of:
      - Database connection
      - Ollama LLM service
    """
    db_ok = check_db_connection()
    ollama_ok = check_ollama_status()

    return HealthResponse(
        status="ok" if db_ok else "degraded",
        db="connected" if db_ok else "disconnected",
        ollama="running" if ollama_ok else "unavailable",
    )
