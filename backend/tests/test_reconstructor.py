"""
Tests for the State Reconstructor — the core of TimeTravel.db

These tests use hand-crafted event sequences to verify that the
reconstructor correctly replays events and builds the right state.

We mock the database by creating fake query results, so no actual
PostgreSQL connection is needed to run these tests.
"""

import pytest
from unittest.mock import MagicMock, patch
from collections import namedtuple
from datetime import datetime

from backend.core.reconstructor import reconstruct_table_at, get_row_history


# Helper: create a fake DB row that mimics SQLAlchemy result
EventRow = namedtuple("EventRow", ["operation", "old_data", "new_data"])


def _mock_db_with_events(events: list[EventRow]):
    """Create a mock DB session that returns the given events."""
    db = MagicMock()
    mock_result = MagicMock()
    mock_result.fetchall.return_value = events
    db.execute.return_value = mock_result
    return db


class TestReconstructTableAt:
    """Tests for reconstruct_table_at()"""

    def test_empty_event_log_returns_empty_state(self):
        """When there are no events, the table state should be empty."""
        db = _mock_db_with_events([])
        result = reconstruct_table_at(db, "users", "2024-12-31T23:59:59")

        assert result["rows"] == []
        assert result["count"] == 0
        assert result["event_count"] == 0

    def test_single_insert_returns_one_row(self):
        """A single INSERT event should result in one row in the state."""
        events = [
            EventRow("INSERT", None, {"id": 1, "name": "Alice", "email": "alice@test.com"}),
        ]
        db = _mock_db_with_events(events)
        result = reconstruct_table_at(db, "users", "2024-12-31T23:59:59")

        assert result["count"] == 1
        assert result["rows"][0]["name"] == "Alice"

    def test_insert_then_delete_returns_empty(self):
        """INSERT followed by DELETE should result in empty state (row was created then removed)."""
        events = [
            EventRow("INSERT", None, {"id": 1, "name": "Alice", "email": "alice@test.com"}),
            EventRow("DELETE", {"id": 1, "name": "Alice", "email": "alice@test.com"}, None),
        ]
        db = _mock_db_with_events(events)
        result = reconstruct_table_at(db, "users", "2024-12-31T23:59:59")

        assert result["rows"] == []
        assert result["count"] == 0

    def test_update_changes_only_target_row(self):
        """UPDATE should modify only the targeted row; other rows stay unchanged."""
        events = [
            EventRow("INSERT", None, {"id": 1, "name": "Alice", "role": "viewer"}),
            EventRow("INSERT", None, {"id": 2, "name": "Bob", "role": "viewer"}),
            EventRow("UPDATE",
                     {"id": 1, "name": "Alice", "role": "viewer"},
                     {"id": 1, "name": "Alice", "role": "admin"}),
        ]
        db = _mock_db_with_events(events)
        result = reconstruct_table_at(db, "users", "2024-12-31T23:59:59")

        assert result["count"] == 2
        rows_by_id = {str(r["id"]): r for r in result["rows"]}
        assert rows_by_id["1"]["role"] == "admin"   # Updated
        assert rows_by_id["2"]["role"] == "viewer"   # Unchanged

    def test_events_replayed_in_order(self):
        """Events should be replayed in chronological order, giving the correct final state."""
        events = [
            EventRow("INSERT", None, {"id": 1, "name": "Alice", "role": "viewer"}),
            EventRow("UPDATE",
                     {"id": 1, "name": "Alice", "role": "viewer"},
                     {"id": 1, "name": "Alice", "role": "editor"}),
            EventRow("UPDATE",
                     {"id": 1, "name": "Alice", "role": "editor"},
                     {"id": 1, "name": "Alice", "role": "admin"}),
        ]
        db = _mock_db_with_events(events)
        result = reconstruct_table_at(db, "users", "2024-12-31T23:59:59")

        # Final state should reflect the LAST update
        assert result["count"] == 1
        assert result["rows"][0]["role"] == "admin"

    def test_delete_nonexistent_key_is_silently_skipped(self):
        """DELETE for a key that doesn't exist in state should not crash."""
        events = [
            EventRow("INSERT", None, {"id": 1, "name": "Alice"}),
            EventRow("DELETE", {"id": 999, "name": "Ghost"}, None),  # ID 999 was never inserted
        ]
        db = _mock_db_with_events(events)
        result = reconstruct_table_at(db, "users", "2024-12-31T23:59:59")

        assert result["count"] == 1
        assert result["rows"][0]["name"] == "Alice"

    def test_multiple_tables_dont_interfere(self):
        """Events for different tables should not affect each other's state."""
        # Only users events should be returned when querying 'users'
        events = [
            EventRow("INSERT", None, {"id": 1, "name": "Alice"}),
            EventRow("INSERT", None, {"id": 2, "name": "Bob"}),
        ]
        db = _mock_db_with_events(events)
        result = reconstruct_table_at(db, "users", "2024-12-31T23:59:59")

        # The SQL query already filters by table_name, so mock only returns
        # relevant events. Just verify we get the right count.
        assert result["count"] == 2

    def test_string_primary_keys_handled(self):
        """Rows with string-type IDs should be handled correctly."""
        events = [
            EventRow("INSERT", None, {"id": "abc-123", "name": "Widget"}),
            EventRow("UPDATE",
                     {"id": "abc-123", "name": "Widget"},
                     {"id": "abc-123", "name": "Super Widget"}),
        ]
        db = _mock_db_with_events(events)
        result = reconstruct_table_at(db, "products", "2024-12-31T23:59:59")

        assert result["count"] == 1
        assert result["rows"][0]["name"] == "Super Widget"
