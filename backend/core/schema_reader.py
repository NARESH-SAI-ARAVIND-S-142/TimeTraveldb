"""
TimeTravel.db — Schema Reader

Introspects the event_log to discover tracked tables and their columns.
This avoids hardcoding table names — the system auto-discovers what
it's tracking based on what events exist.
"""

import logging
from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def get_tracked_tables(db: Session) -> list[str]:
    """
    Get the list of all table names that have events in event_log.
    
    Returns:
        Sorted list of unique table names (e.g., ['orders', 'users'])
    """
    result = db.execute(text(
        "SELECT DISTINCT table_name FROM event_log ORDER BY table_name"
    ))
    tables = [row[0] for row in result.fetchall()]
    logger.info(f"Found {len(tables)} tracked tables: {tables}")
    return tables


def get_table_columns(db: Session, table_name: str) -> list[str]:
    """
    Discover the columns of a tracked table by inspecting JSONB keys
    from the most recent event.
    
    We look at new_data for INSERT/UPDATE events since it contains
    the full row structure. Falls back to old_data for DELETE-only tables.
    
    Returns:
        Sorted list of column names (e.g., ['created_at', 'email', 'id', 'name', 'role'])
    """
    # Try new_data first (INSERT/UPDATE events)
    result = db.execute(text("""
        SELECT DISTINCT jsonb_object_keys(new_data) AS col
        FROM event_log
        WHERE table_name = :table_name
          AND new_data IS NOT NULL
        ORDER BY col
    """), {"table_name": table_name})
    
    columns = [row[0] for row in result.fetchall()]
    
    if columns:
        return columns

    # Fallback: try old_data (DELETE events)
    result = db.execute(text("""
        SELECT DISTINCT jsonb_object_keys(old_data) AS col
        FROM event_log
        WHERE table_name = :table_name
          AND old_data IS NOT NULL
        ORDER BY col
    """), {"table_name": table_name})
    
    columns = [row[0] for row in result.fetchall()]
    return columns
