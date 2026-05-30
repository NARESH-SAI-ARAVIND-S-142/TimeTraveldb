"""
TimeTravel.db — State Reconstructor ⭐ THE HEART OF THE SYSTEM

This module replays events from the event_log to rebuild the exact state
of any tracked table at any point in the past.

Algorithm:
  1. Query all events for the table WHERE changed_at <= target_timestamp
  2. Sort by (changed_at ASC, id ASC) to ensure deterministic ordering
  3. Start with empty state: {}
  4. Replay each event:
     - INSERT → add the row to state
     - UPDATE → replace the row in state
     - DELETE → remove the row from state
  5. Return the final state as a list of row dicts

Time complexity: O(n) where n = number of events up to the target timestamp
Space complexity: O(m) where m = number of live rows at the target timestamp

This is essentially event sourcing — the event_log is the single source
of truth, and the current state is just a projection of all past events.

Trade-off: We replay ALL events from the beginning every time. At scale,
you'd use snapshots (periodic materialized views) to reduce replay cost.
For 100K events, this runs in ~1-2 seconds which is acceptable.
"""

import time
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def reconstruct_table_at(
    db: Session,
    table_name: str,
    target_timestamp: str,
) -> dict:
    """
    Reconstruct the state of a table at a specific point in time.
    
    Args:
        db: SQLAlchemy database session
        table_name: Name of the tracked table (e.g., 'users', 'orders')
        target_timestamp: ISO 8601 timestamp (e.g., '2024-01-15T10:30:00')
    
    Returns:
        dict with keys:
            - rows: list of row dicts representing the table state
            - count: number of rows in the reconstructed state
            - event_count: number of events replayed
            - reconstruction_time_ms: time taken to reconstruct in milliseconds
    
    Example:
        result = reconstruct_table_at(db, 'users', '2024-01-15T10:30:00')
        # result['rows'] = [
        #     {'id': 1, 'name': 'Alice', 'email': 'alice@example.com', ...},
        #     {'id': 2, 'name': 'Bob', 'email': 'bob@example.com', ...},
        # ]
    """
    start_time = time.perf_counter()

    # ── Step 1: Query all events for this table up to the target time ──
    # Using raw SQL for performance (avoids ORM overhead on large datasets)
    # The composite index (table_name, changed_at) makes this a fast range scan
    query = text("""
        SELECT operation, old_data, new_data
        FROM event_log
        WHERE table_name = :table_name
          AND changed_at <= :target_timestamp
        ORDER BY changed_at ASC, id ASC
    """)

    result = db.execute(query, {
        "table_name": table_name,
        "target_timestamp": target_timestamp,
    })
    events = result.fetchall()

    # ── Step 2: Replay events to build state ──
    # Key = row primary key (as string for consistent hashing)
    # Value = full row dict
    state: dict[str, dict] = {}
    event_count = 0

    for event in events:
        operation = event.operation
        old_data = event.old_data
        new_data = event.new_data
        event_count += 1

        if operation == "INSERT":
            # Add the new row to state
            if new_data and "id" in new_data:
                row_key = str(new_data["id"])
                state[row_key] = new_data

        elif operation == "UPDATE":
            # Replace the existing row with the updated version
            if new_data and "id" in new_data:
                row_key = str(new_data["id"])
                state[row_key] = new_data

        elif operation == "DELETE":
            # Remove the row from state
            # Use old_data because new_data is NULL for deletes
            if old_data and "id" in old_data:
                row_key = str(old_data["id"])
                # Silently skip if key doesn't exist
                # (can happen if events are partially replayed or corrupted)
                state.pop(row_key, None)

    # ── Step 3: Calculate performance metrics ──
    elapsed_ms = (time.perf_counter() - start_time) * 1000

    logger.info(
        f"Reconstructed {event_count} events for '{table_name}' "
        f"at {target_timestamp} → {len(state)} rows in {elapsed_ms:.1f}ms"
    )

    return {
        "rows": list(state.values()),
        "count": len(state),
        "event_count": event_count,
        "reconstruction_time_ms": round(elapsed_ms, 2),
    }


def get_row_history(
    db: Session,
    table_name: str,
    row_id: str,
) -> list[dict]:
    """
    Get the complete event history for a specific row.
    
    Args:
        db: SQLAlchemy database session
        table_name: Name of the tracked table
        row_id: The primary key value of the row (as string)
    
    Returns:
        List of event dicts ordered by time, each containing:
        - id, operation, old_data, new_data, changed_at, changed_by
    
    This is used by the /history/{table}/{row_id} endpoint to show
    the full timeline of changes for a single entity.
    """
    query = text("""
        SELECT id, table_name, operation, old_data, new_data, changed_at, changed_by
        FROM event_log
        WHERE table_name = :table_name
          AND (
            new_data->>'id' = :row_id
            OR old_data->>'id' = :row_id
          )
        ORDER BY changed_at ASC, id ASC
    """)

    result = db.execute(query, {
        "table_name": table_name,
        "row_id": str(row_id),
    })

    events = []
    for row in result.fetchall():
        events.append({
            "id": row.id,
            "table_name": row.table_name,
            "operation": row.operation,
            "old_data": row.old_data,
            "new_data": row.new_data,
            "changed_at": row.changed_at.isoformat() if row.changed_at else None,
            "changed_by": row.changed_by,
        })

    return events
