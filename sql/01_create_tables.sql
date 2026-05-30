-- ============================================================
-- TimeTravel.db — 01_create_tables.sql
-- Creates the core event_log table and sample tracked tables
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- 1. EVENT_LOG — The heart of the system
--    Every INSERT/UPDATE/DELETE on tracked tables is recorded
--    here as an immutable, append-only JSONB event.
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS event_log (
    id          BIGSERIAL       PRIMARY KEY,
    table_name  TEXT            NOT NULL,                     -- e.g. 'users', 'orders'
    operation   TEXT            NOT NULL                      -- 'INSERT', 'UPDATE', 'DELETE'
                                CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    old_data    JSONB,                                        -- NULL for INSERT
    new_data    JSONB,                                        -- NULL for DELETE
    changed_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW(),       -- when the change happened
    changed_by  TEXT            DEFAULT current_user           -- who made the change
);

-- Add a comment explaining the table's purpose (shows up in pgAdmin, \d+, etc.)
COMMENT ON TABLE event_log IS
    'Append-only event log capturing every row change on tracked tables. '
    'Each row stores the before/after state as JSONB, enabling time-travel queries.';

-- ────────────────────────────────────────────────────────────
-- 2. USERS — Sample tracked table
--    Represents a typical users table in a SaaS app.
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id          SERIAL          PRIMARY KEY,
    name        TEXT            NOT NULL,
    email       TEXT            NOT NULL UNIQUE,
    role        TEXT            NOT NULL DEFAULT 'viewer'
                                CHECK (role IN ('admin', 'editor', 'viewer')),
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE users IS 'Demo table: SaaS user accounts. Tracked by event_log triggers.';

-- ────────────────────────────────────────────────────────────
-- 3. ORDERS — Sample tracked table
--    Represents an e-commerce orders table.
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders (
    id          SERIAL          PRIMARY KEY,
    user_id     INTEGER         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product     TEXT            NOT NULL,
    amount      NUMERIC(10,2)   NOT NULL CHECK (amount >= 0),
    status      TEXT            NOT NULL DEFAULT 'pending'
                                CHECK (status IN ('pending', 'confirmed', 'shipped', 'delivered', 'cancelled')),
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE orders IS 'Demo table: e-commerce orders. Tracked by event_log triggers.';
