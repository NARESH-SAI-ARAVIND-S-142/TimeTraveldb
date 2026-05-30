-- ============================================================
-- TimeTravel.db — 04_seed_data.sql
-- Realistic seed data with temporal spread for demo purposes
--
-- Strategy:
--   1. Insert 20 users (→ 20 INSERT events)
--   2. Insert 50 orders (→ 50 INSERT events)
--   3. Simulate role changes on users (→ 10 UPDATE events)
--   4. Simulate order status progression (→ 30 UPDATE events)
--   5. Simulate some user deletions (→ 3 DELETE events)
--   6. Simulate order cancellations (→ 5 UPDATE events)
--   Total: ~118 events across multiple time windows
-- ============================================================

-- ════════════════════════════════════════════════════════════
-- PHASE 1: Initial user registrations
-- (These trigger INSERT events automatically via the trigger)
-- ════════════════════════════════════════════════════════════

INSERT INTO users (name, email, role) VALUES
    ('Alice Chen',       'alice@example.com',     'admin'),
    ('Bob Williams',     'bob@example.com',       'editor'),
    ('Charlie Davis',    'charlie@example.com',   'viewer'),
    ('Diana Martinez',   'diana@example.com',     'editor'),
    ('Ethan Brown',      'ethan@example.com',     'viewer'),
    ('Fiona Garcia',     'fiona@example.com',     'viewer'),
    ('George Wilson',    'george@example.com',     'editor'),
    ('Hannah Lee',       'hannah@example.com',    'viewer'),
    ('Ivan Patel',       'ivan@example.com',      'viewer'),
    ('Julia Kim',        'julia@example.com',     'admin'),
    ('Kevin Nguyen',     'kevin@example.com',     'viewer'),
    ('Laura Thompson',   'laura@example.com',     'editor'),
    ('Mike Johnson',     'mike@example.com',      'viewer'),
    ('Nina Roberts',     'nina@example.com',      'viewer'),
    ('Oscar Hernandez',  'oscar@example.com',     'editor'),
    ('Priya Sharma',     'priya@example.com',     'viewer'),
    ('Quinn Foster',     'quinn@example.com',     'viewer'),
    ('Rachel Adams',     'rachel@example.com',    'editor'),
    ('Sam Taylor',       'sam@example.com',       'viewer'),
    ('Tina Wang',        'tina@example.com',      'viewer');

-- ════════════════════════════════════════════════════════════
-- PHASE 2: Initial orders (placed by users)
-- (Each INSERT triggers an event automatically)
-- ════════════════════════════════════════════════════════════

INSERT INTO orders (user_id, product, amount, status) VALUES
    (1,  'MacBook Pro 16"',        2499.00, 'pending'),
    (1,  'Magic Keyboard',          199.00, 'pending'),
    (2,  'Dell XPS 15',            1799.00, 'pending'),
    (2,  'USB-C Hub',                49.99, 'pending'),
    (3,  'Sony WH-1000XM5',         348.00, 'pending'),
    (3,  'AirPods Pro',             249.00, 'pending'),
    (4,  'Samsung Galaxy S24',      999.00, 'pending'),
    (4,  'Galaxy Watch 6',          329.00, 'pending'),
    (5,  'iPad Air',                599.00, 'pending'),
    (5,  'Apple Pencil',            129.00, 'pending'),
    (6,  'Kindle Paperwhite',       139.99, 'pending'),
    (6,  'Echo Dot',                 49.99, 'pending'),
    (7,  'LG UltraWide Monitor',    699.00, 'pending'),
    (7,  'Mechanical Keyboard',     159.00, 'pending'),
    (8,  'Nintendo Switch OLED',    349.99, 'pending'),
    (8,  'Pro Controller',           69.99, 'pending'),
    (9,  'Bose QC Ultra',           429.00, 'pending'),
    (9,  'Sony A7 IV',             2498.00, 'pending'),
    (10, 'ThinkPad X1 Carbon',     1649.00, 'pending'),
    (10, 'Thunderbolt Dock',        299.00, 'pending'),
    (11, 'iPhone 15 Pro',          1199.00, 'pending'),
    (11, 'MagSafe Charger',          39.00, 'pending'),
    (12, 'Pixel 8 Pro',             999.00, 'pending'),
    (12, 'Pixel Watch 2',           349.00, 'pending'),
    (13, 'Surface Pro 10',         1599.00, 'pending'),
    (13, 'Surface Pen',             129.99, 'pending'),
    (14, 'Canon EOS R6',           2499.00, 'pending'),
    (14, 'RF 24-70mm Lens',        2299.00, 'pending'),
    (15, 'Razer Blade 16',         2799.00, 'pending'),
    (15, 'Razer Mouse',              79.99, 'pending'),
    (16, 'ASUS ROG Laptop',        1999.00, 'pending'),
    (16, 'ROG Monitor',             549.00, 'pending'),
    (17, 'Dyson V15 Detect',        749.99, 'pending'),
    (17, 'Dyson Air Purifier',      599.99, 'pending'),
    (18, 'Herman Miller Chair',    1395.00, 'pending'),
    (18, 'Standing Desk',           699.00, 'pending'),
    (19, 'Sony PS5',                499.99, 'pending'),
    (19, 'DualSense Controller',     69.99, 'pending'),
    (20, 'Steam Deck OLED',         549.00, 'pending'),
    (20, 'Carrying Case',            49.99, 'pending'),
    (1,  'AirPods Max',             549.00, 'pending'),
    (3,  'Kindle Scribe',           339.99, 'pending'),
    (5,  'Apple Watch Ultra 2',     799.00, 'pending'),
    (7,  'LG C3 OLED TV',         1296.99, 'pending'),
    (9,  'DJI Mini 4 Pro',          759.00, 'pending'),
    (11, 'HomePod mini',             99.00, 'pending'),
    (13, 'Xbox Series X',           499.99, 'pending'),
    (15, 'Corsair Headset',         149.99, 'pending'),
    (17, 'Roomba j9+',              899.99, 'pending'),
    (19, 'Meta Quest 3',            499.99, 'pending');

-- ════════════════════════════════════════════════════════════
-- PHASE 3: User role promotions (simulating admin actions)
-- (Each UPDATE triggers an event with old_data + new_data)
-- ════════════════════════════════════════════════════════════

-- Promote some viewers to editors
UPDATE users SET role = 'editor'  WHERE email = 'charlie@example.com';
UPDATE users SET role = 'editor'  WHERE email = 'ethan@example.com';
UPDATE users SET role = 'editor'  WHERE email = 'fiona@example.com';
UPDATE users SET role = 'editor'  WHERE email = 'ivan@example.com';

-- Promote some editors to admins
UPDATE users SET role = 'admin'   WHERE email = 'bob@example.com';
UPDATE users SET role = 'admin'   WHERE email = 'diana@example.com';

-- Update user names (e.g., name changes after marriage)
UPDATE users SET name = 'Charlie Davis-Smith'  WHERE email = 'charlie@example.com';
UPDATE users SET name = 'Hannah Lee-Park'      WHERE email = 'hannah@example.com';

-- Update user emails
UPDATE users SET email = 'alice.chen@company.com'  WHERE name = 'Alice Chen';
UPDATE users SET email = 'julia.kim@company.com'   WHERE name = 'Julia Kim';

-- ════════════════════════════════════════════════════════════
-- PHASE 4: Order status progression (simulating fulfillment)
-- (Each UPDATE triggers an event automatically)
-- ════════════════════════════════════════════════════════════

-- Confirm a batch of orders
UPDATE orders SET status = 'confirmed' WHERE id IN (1, 2, 3, 4, 5, 6, 7, 8, 9, 10);

-- Ship some confirmed orders
UPDATE orders SET status = 'shipped' WHERE id IN (1, 2, 3, 4, 5, 6);

-- Deliver some shipped orders
UPDATE orders SET status = 'delivered' WHERE id IN (1, 2, 3);

-- Confirm more orders
UPDATE orders SET status = 'confirmed' WHERE id IN (11, 12, 13, 14, 15, 16, 17, 18, 19, 20);

-- Ship more
UPDATE orders SET status = 'shipped' WHERE id IN (11, 12, 13, 14);

-- Deliver more
UPDATE orders SET status = 'delivered' WHERE id IN (11, 12);

-- ════════════════════════════════════════════════════════════
-- PHASE 5: Order cancellations
-- ════════════════════════════════════════════════════════════

UPDATE orders SET status = 'cancelled' WHERE id IN (9, 10, 19, 20, 39);

-- ════════════════════════════════════════════════════════════
-- PHASE 6: User deletions (simulating account closures)
-- (Each DELETE triggers an event with old_data captured)
--
-- Note: CASCADE will also delete their orders and trigger
-- events on the orders table.
-- ════════════════════════════════════════════════════════════

-- Delete users who "closed their accounts"
DELETE FROM users WHERE email = 'quinn@example.com';
DELETE FROM users WHERE email = 'sam@example.com';
DELETE FROM users WHERE email = 'tina@example.com';

-- ════════════════════════════════════════════════════════════
-- SUMMARY: After running this script, event_log should contain:
--   ~20 user INSERT events
--   ~50 order INSERT events
--   ~10 user UPDATE events
--   ~30+ order UPDATE events (status changes)
--   ~5 order cancellation UPDATE events
--   ~3 user DELETE events
--   ~6+ order CASCADE DELETE events
--   ─────────────────────────────
--   Total: ~120+ events
-- ════════════════════════════════════════════════════════════
