-- ============================================================
-- TimeTravel.db — 03_create_indexes.sql
-- Performance indexes for the event_log table
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- INDEX 1: Composite index on (table_name, changed_at)
--
-- This is THE critical index for the reconstructor.
-- Every time-travel query does:
--   WHERE table_name = X AND changed_at <= target_timestamp
--   ORDER BY changed_at ASC, id ASC
--
-- Without this index: full table scan → O(n) where n = ALL events
-- With this index: range scan on B-tree → only reads relevant events
--
-- At 100K events, this is the difference between 50ms and 5000ms.
-- ────────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_event_log_table_time
    ON event_log (table_name, changed_at);

-- ────────────────────────────────────────────────────────────
-- INDEX 2: Expression index on (new_data->>'id', table_name)
--
-- Used by the /history/{table}/{row_id} endpoint to quickly
-- find all events for a specific row across all time.
--
-- This is an EXPRESSION index because 'id' lives inside a JSONB
-- column, not a regular column. PostgreSQL handles this via
-- the ->> operator which extracts a text value from JSONB.
--
-- Note: We also index old_data->>'id' for DELETE events where
-- new_data is NULL.
-- ────────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_event_log_new_row_id
    ON event_log ((new_data->>'id'), table_name);

CREATE INDEX IF NOT EXISTS idx_event_log_old_row_id
    ON event_log ((old_data->>'id'), table_name);

-- ────────────────────────────────────────────────────────────
-- INDEX 3: Operation type index (optional, but helps with analytics)
--
-- Useful for queries like "how many deletes happened last week?"
-- or filtering events by operation type in the history view.
-- ────────────────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_event_log_operation
    ON event_log (operation);
