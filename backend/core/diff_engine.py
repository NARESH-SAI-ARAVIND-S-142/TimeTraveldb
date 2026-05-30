"""
TimeTravel.db — Diff Engine

Compares two reconstructed table states and identifies:
  - Added rows (in state_b but not state_a)
  - Removed rows (in state_a but not state_b)
  - Modified rows (in both but with different values)
  - Unchanged count (rows that are identical in both states)

This is a PURE FUNCTION — it has no database dependency. It takes two
lists of row dicts and returns the diff. This makes it trivially testable.

Algorithm:
  1. Convert both state lists to dicts keyed by row ID
  2. Find keys in B but not A → added
  3. Find keys in A but not B → removed
  4. Find keys in both → compare field by field
  5. If any field differs → modified (with list of changed fields)
  6. If all fields match → unchanged

Time complexity: O(n + m) where n, m = number of rows in each state
Space complexity: O(n + m) for the output dicts
"""

from typing import Any


def compute_diff(
    state_a: list[dict],
    state_b: list[dict],
) -> dict:
    """
    Compare two table states and return row-level differences.
    
    Args:
        state_a: List of row dicts at time A (the "before" state)
        state_b: List of row dicts at time B (the "after" state)
    
    Returns:
        dict with keys:
            - added: list of rows present in B but not in A
            - removed: list of rows present in A but not in B
            - modified: list of {before, after, changed_fields} for changed rows
            - unchanged: count of rows identical in both states
    
    Example:
        state_a = [{'id': 1, 'name': 'Alice', 'role': 'viewer'}]
        state_b = [{'id': 1, 'name': 'Alice', 'role': 'admin'}]
        diff = compute_diff(state_a, state_b)
        # diff['modified'][0]['changed_fields'] == ['role']
    """
    # ── Step 1: Index both states by row ID ──
    # We convert IDs to strings for consistent comparison
    # (JSONB may store them as ints or strings depending on the source)
    map_a = _index_by_id(state_a)
    map_b = _index_by_id(state_b)

    keys_a = set(map_a.keys())
    keys_b = set(map_b.keys())

    # ── Step 2: Categorize each row ──
    added_keys    = keys_b - keys_a    # in B but not A
    removed_keys  = keys_a - keys_b    # in A but not B
    common_keys   = keys_a & keys_b    # in both

    # ── Step 3: Build result lists ──
    added = [map_b[k] for k in sorted(added_keys)]
    removed = [map_a[k] for k in sorted(removed_keys)]

    modified = []
    unchanged_count = 0

    for key in sorted(common_keys):
        row_a = map_a[key]
        row_b = map_b[key]

        # Find which fields changed between the two versions
        changed_fields = _find_changed_fields(row_a, row_b)

        if changed_fields:
            modified.append({
                "before": row_a,
                "after": row_b,
                "changed_fields": changed_fields,
            })
        else:
            unchanged_count += 1

    return {
        "added": added,
        "removed": removed,
        "modified": modified,
        "unchanged": unchanged_count,
    }


def _index_by_id(rows: list[dict]) -> dict[str, dict]:
    """
    Convert a list of row dicts into a dict keyed by the row's 'id' field.
    
    Handles both int and string IDs by converting to string.
    If a row has no 'id' field, it's skipped with a warning.
    """
    indexed = {}
    for row in rows:
        if "id" in row:
            key = str(row["id"])
            indexed[key] = row
    return indexed


def _find_changed_fields(row_a: dict, row_b: dict) -> list[str]:
    """
    Compare two row dicts field-by-field and return the list of
    field names that have different values.
    
    Handles:
      - Fields present in both rows with different values
      - Fields added in row_b (not in row_a)
      - Fields removed from row_b (in row_a but not row_b)
    """
    all_fields = set(row_a.keys()) | set(row_b.keys())
    changed = []

    for field in sorted(all_fields):
        val_a = row_a.get(field)
        val_b = row_b.get(field)

        # Normalize comparison: treat None and missing key as equal
        if val_a != val_b:
            changed.append(field)

    return changed
