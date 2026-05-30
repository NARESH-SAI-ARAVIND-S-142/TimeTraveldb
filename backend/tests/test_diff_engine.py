"""
Tests for the Diff Engine

The diff engine is a pure function — it takes two lists of row dicts
and returns the diff. No database, no mocking, just data in → data out.
"""

import pytest
from backend.core.diff_engine import compute_diff


class TestComputeDiff:
    """Tests for compute_diff()"""

    def test_identical_states_return_no_changes(self):
        """When both states are identical, there should be zero changes."""
        state = [
            {"id": 1, "name": "Alice", "role": "admin"},
            {"id": 2, "name": "Bob", "role": "viewer"},
        ]
        diff = compute_diff(state, state)

        assert diff["added"] == []
        assert diff["removed"] == []
        assert diff["modified"] == []
        assert diff["unchanged"] == 2

    def test_new_row_appears_in_added(self):
        """A row present in state_b but not state_a should be in 'added'."""
        state_a = [
            {"id": 1, "name": "Alice"},
        ]
        state_b = [
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
        ]
        diff = compute_diff(state_a, state_b)

        assert len(diff["added"]) == 1
        assert diff["added"][0]["name"] == "Bob"
        assert diff["unchanged"] == 1

    def test_deleted_row_appears_in_removed(self):
        """A row present in state_a but not state_b should be in 'removed'."""
        state_a = [
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
        ]
        state_b = [
            {"id": 1, "name": "Alice"},
        ]
        diff = compute_diff(state_a, state_b)

        assert len(diff["removed"]) == 1
        assert diff["removed"][0]["name"] == "Bob"
        assert diff["unchanged"] == 1

    def test_changed_field_detected_in_modified(self):
        """A row with changed fields should appear in 'modified' with correct changed_fields."""
        state_a = [
            {"id": 1, "name": "Alice", "role": "viewer"},
        ]
        state_b = [
            {"id": 1, "name": "Alice", "role": "admin"},
        ]
        diff = compute_diff(state_a, state_b)

        assert len(diff["modified"]) == 1
        mod = diff["modified"][0]
        assert mod["before"]["role"] == "viewer"
        assert mod["after"]["role"] == "admin"
        assert "role" in mod["changed_fields"]
        assert "name" not in mod["changed_fields"]

    def test_multiple_fields_changed(self):
        """When multiple fields change, all should be listed in changed_fields."""
        state_a = [
            {"id": 1, "name": "Alice Chen", "email": "alice@old.com", "role": "viewer"},
        ]
        state_b = [
            {"id": 1, "name": "Alice Smith", "email": "alice@new.com", "role": "viewer"},
        ]
        diff = compute_diff(state_a, state_b)

        assert len(diff["modified"]) == 1
        changed = diff["modified"][0]["changed_fields"]
        assert "name" in changed
        assert "email" in changed
        assert "role" not in changed

    def test_empty_states(self):
        """Two empty states should return zero changes."""
        diff = compute_diff([], [])
        assert diff["added"] == []
        assert diff["removed"] == []
        assert diff["modified"] == []
        assert diff["unchanged"] == 0

    def test_complex_scenario(self):
        """Combined adds, removes, modifies, and unchanged in one diff."""
        state_a = [
            {"id": 1, "name": "Alice", "role": "admin"},    # unchanged
            {"id": 2, "name": "Bob", "role": "viewer"},      # will be modified
            {"id": 3, "name": "Charlie", "role": "editor"},   # will be removed
        ]
        state_b = [
            {"id": 1, "name": "Alice", "role": "admin"},    # unchanged
            {"id": 2, "name": "Bob", "role": "admin"},       # modified: role changed
            {"id": 4, "name": "Diana", "role": "viewer"},    # added
        ]
        diff = compute_diff(state_a, state_b)

        assert diff["unchanged"] == 1        # Alice
        assert len(diff["modified"]) == 1    # Bob
        assert len(diff["removed"]) == 1     # Charlie
        assert len(diff["added"]) == 1       # Diana
        assert diff["modified"][0]["changed_fields"] == ["role"]
