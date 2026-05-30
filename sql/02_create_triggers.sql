-- ============================================================
-- TimeTravel.db — 02_create_triggers.sql
-- Generic trigger function + attachments to tracked tables
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- TRIGGER FUNCTION: capture_changes()
--
-- This is a GENERIC function that works on ANY table.
-- It uses TG_TABLE_NAME to know which table fired the trigger,
-- and TG_OP to know the operation (INSERT/UPDATE/DELETE).
--
-- Design decisions:
--   • row_to_json() converts OLD/NEW row data to JSONB
--   • We store the FULL row, not just changed columns, because:
--     1. It simplifies the reconstructor (no need to merge patches)
--     2. Storage is cheap; developer time is expensive
--     3. Full snapshots make debugging much easier
--   • RETURN NEW (or OLD for DELETE) so the original operation
--     still completes — the trigger is AFTER, not INSTEAD OF
-- ────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION capture_changes()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO event_log (table_name, operation, old_data, new_data, changed_at, changed_by)
        VALUES (
            TG_TABLE_NAME,
            'INSERT',
            NULL,                           -- no old data for inserts
            row_to_json(NEW)::JSONB,        -- full new row as JSONB
            NOW(),
            current_user
        );
        RETURN NEW;

    ELSIF TG_OP = 'UPDATE' THEN
        -- Only log if something actually changed
        -- (prevents empty events from redundant UPDATE statements)
        IF OLD IS DISTINCT FROM NEW THEN
            INSERT INTO event_log (table_name, operation, old_data, new_data, changed_at, changed_by)
            VALUES (
                TG_TABLE_NAME,
                'UPDATE',
                row_to_json(OLD)::JSONB,    -- full old row
                row_to_json(NEW)::JSONB,    -- full new row
                NOW(),
                current_user
            );
        END IF;
        RETURN NEW;

    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO event_log (table_name, operation, old_data, new_data, changed_at, changed_by)
        VALUES (
            TG_TABLE_NAME,
            'DELETE',
            row_to_json(OLD)::JSONB,        -- full deleted row
            NULL,                            -- no new data for deletes
            NOW(),
            current_user
        );
        RETURN OLD;
    END IF;

    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION capture_changes() IS
    'Generic trigger function that logs every row change to event_log as JSONB. '
    'Attach this to any table to enable time-travel queries on it.';

-- ────────────────────────────────────────────────────────────
-- ATTACH TRIGGERS TO TRACKED TABLES
--
-- We use AFTER triggers (not BEFORE) because:
--   1. The row has already been validated and committed
--   2. We don't want to interfere with the original operation
--   3. We get the final state of the row after all defaults are applied
--
-- FOR EACH ROW ensures we capture individual row changes,
-- not statement-level summaries.
-- ────────────────────────────────────────────────────────────

-- Drop existing triggers first (idempotent script)
DROP TRIGGER IF EXISTS trg_users_capture ON users;
DROP TRIGGER IF EXISTS trg_orders_capture ON orders;

-- Attach to users table
CREATE TRIGGER trg_users_capture
    AFTER INSERT OR UPDATE OR DELETE ON users
    FOR EACH ROW
    EXECUTE FUNCTION capture_changes();

-- Attach to orders table
CREATE TRIGGER trg_orders_capture
    AFTER INSERT OR UPDATE OR DELETE ON orders
    FOR EACH ROW
    EXECUTE FUNCTION capture_changes();
