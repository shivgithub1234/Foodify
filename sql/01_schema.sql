-- ---------------------------------------------------------------------------
-- Foodify — schema DDL (SQLite)
-- Applied by python/load_sqlite.py before the CSVs are bulk-loaded.
-- Star-ish schema: events / orders are the facts, users / restaurants the dims.
-- ---------------------------------------------------------------------------

DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS restaurants;

-- Dimension: registered users -----------------------------------------------
CREATE TABLE users (
    user_id             TEXT PRIMARY KEY,
    signup_date         TEXT NOT NULL,          -- YYYY-MM-DD
    signup_month        TEXT NOT NULL,          -- YYYY-MM, the cohort key
    city                TEXT NOT NULL,
    age_band            TEXT NOT NULL,
    dietary_preference  TEXT NOT NULL,          -- non_vegetarian | vegetarian | vegan | jain | eggetarian
    acquisition_channel TEXT NOT NULL,
    device              TEXT NOT NULL,
    latent_persona      TEXT NOT NULL           -- simulation ground truth, for validation only
);

-- Dimension: restaurants -----------------------------------------------------
CREATE TABLE restaurants (
    restaurant_id   TEXT PRIMARY KEY,
    restaurant_name TEXT NOT NULL,
    cuisine         TEXT NOT NULL,
    city            TEXT NOT NULL,
    price_band      TEXT NOT NULL,              -- budget | mid | premium
    is_pure_veg     INTEGER NOT NULL,           -- 0/1
    avg_rating      REAL NOT NULL
);

-- Fact: clickstream ----------------------------------------------------------
CREATE TABLE events (
    event_id       TEXT PRIMARY KEY,
    user_id        TEXT NOT NULL REFERENCES users (user_id),
    session_id     TEXT NOT NULL,
    event_ts       TEXT NOT NULL,               -- YYYY-MM-DD HH:MM:SS
    event_date     TEXT NOT NULL,
    event_type     TEXT NOT NULL,               -- session_start | menu_view | add_to_cart | checkout_start | order_placed
    restaurant_id  TEXT NOT NULL REFERENCES restaurants (restaurant_id),
    item_count     INTEGER NOT NULL DEFAULT 0,
    event_value    REAL NOT NULL DEFAULT 0,
    discount_pct   INTEGER NOT NULL DEFAULT 0,
    payment_method TEXT NOT NULL,
    device         TEXT NOT NULL
);

-- Fact: completed orders -----------------------------------------------------
CREATE TABLE orders (
    order_id         TEXT PRIMARY KEY,
    user_id          TEXT NOT NULL REFERENCES users (user_id),
    session_id       TEXT NOT NULL,
    order_ts         TEXT NOT NULL,
    order_date       TEXT NOT NULL,
    order_month      TEXT NOT NULL,
    restaurant_id    TEXT NOT NULL REFERENCES restaurants (restaurant_id),
    item_count       INTEGER NOT NULL,
    gross_value      REAL NOT NULL,
    discount_pct     INTEGER NOT NULL,
    order_value      REAL NOT NULL,             -- net of discount
    payment_method   TEXT NOT NULL,
    device           TEXT NOT NULL,
    delivery_minutes INTEGER NOT NULL
);

CREATE INDEX idx_events_user        ON events (user_id);
CREATE INDEX idx_events_type        ON events (event_type);
CREATE INDEX idx_events_session     ON events (session_id);
CREATE INDEX idx_events_date        ON events (event_date);
CREATE INDEX idx_orders_user        ON orders (user_id);
CREATE INDEX idx_orders_month       ON orders (order_month);
CREATE INDEX idx_orders_restaurant  ON orders (restaurant_id);
