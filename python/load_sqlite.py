#!/usr/bin/env python3
"""Load the generated CSVs into a local SQLite database.

Usage:
    python python/load_sqlite.py

Applies sql/01_schema.sql (DDL + indexes), then bulk-inserts data/*.csv.
The database is rebuilt from scratch on every run.
"""

from __future__ import annotations

import sqlite3

import pandas as pd

import config as cfg

TABLES = {
    "users": "users.csv",
    "restaurants": "restaurants.csv",
    "events": "events.csv",
    "orders": "orders.csv",
}


def main() -> None:
    cfg.ensure_dirs()

    missing = [f for f in TABLES.values() if not (cfg.DATA_DIR / f).exists()]
    if missing:
        raise SystemExit(
            f"missing {', '.join(missing)} in data/ — run python/generate_data.py first"
        )

    if cfg.DB_PATH.exists():
        cfg.DB_PATH.unlink()

    with sqlite3.connect(cfg.DB_PATH) as conn:
        for script in ("01_schema.sql", "02_views.sql"):
            conn.executescript((cfg.SQL_DIR / script).read_text())
            print(f"  applied {script}")

        for table, filename in TABLES.items():
            frame = pd.read_csv(cfg.DATA_DIR / filename)
            frame.to_sql(table, conn, if_exists="append", index=False)
            print(f"  loaded {table:<12} {len(frame):>7,} rows")
        conn.commit()

        counts = conn.execute(
            "SELECT (SELECT COUNT(*) FROM events), (SELECT COUNT(*) FROM orders),"
            "       (SELECT COUNT(DISTINCT user_id) FROM events)"
        ).fetchone()

    print(f"\n{cfg.DB_PATH.relative_to(cfg.ROOT)} ready")
    print(f"  events={counts[0]:,}  orders={counts[1]:,}  active users={counts[2]:,}")


if __name__ == "__main__":
    main()
