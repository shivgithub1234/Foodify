#!/usr/bin/env python3
"""Run the analysis SQL scripts against the SQLite database.

Usage:
    python python/run_sql.py                 # run every analysis script
    python python/run_sql.py 03 04           # run only the matching scripts

Each script's final SELECT is printed to the console and written to
sql/out/<script-name>.csv so the results can be picked up by Excel / Power BI.
"""

from __future__ import annotations

import sqlite3
import sys

import pandas as pd

import config as cfg

# 01_schema.sql and 02_views.sql are DDL and are applied by load_sqlite.py.
ANALYSIS_SCRIPTS = [
    "03_funnel_analysis.sql",
    "04_checkout_friction.sql",
    "05_cohort_retention.sql",
    "06_rfm_personas.sql",
    "07_persona_profile.sql",
    "08_kpi_summary.sql",
    "09_monthly_kpis.sql",
]


def split_statements(sql: str) -> list[str]:
    """Split on ';' and drop comment-only / empty fragments."""
    out = []
    for raw in sql.split(";"):
        body = "\n".join(
            line for line in raw.splitlines() if not line.strip().startswith("--")
        ).strip()
        if body:
            out.append(raw.strip())
    return out


def run_script(conn: sqlite3.Connection, name: str) -> pd.DataFrame:
    statements = split_statements((cfg.SQL_DIR / name).read_text())
    if not statements:
        raise SystemExit(f"{name} contains no statements")
    # Everything before the last statement sets up views / temp tables.
    for stmt in statements[:-1]:
        conn.execute(stmt)
    return pd.read_sql_query(statements[-1], conn)


def main() -> None:
    cfg.ensure_dirs()
    if not cfg.DB_PATH.exists():
        raise SystemExit("data/foodify.db not found — run python/load_sqlite.py first")

    wanted = sys.argv[1:]
    scripts = [
        s for s in ANALYSIS_SCRIPTS if not wanted or any(w in s for w in wanted)
    ]
    if not scripts:
        raise SystemExit(f"no scripts matched {wanted!r}; available: {ANALYSIS_SCRIPTS}")

    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", 40)

    with sqlite3.connect(cfg.DB_PATH) as conn:
        for name in scripts:
            frame = run_script(conn, name)
            out_path = cfg.SQL_OUT_DIR / f"{name.removesuffix('.sql')}.csv"
            frame.to_csv(out_path, index=False)

            print(f"\n{'=' * 78}\n{name}  ({len(frame):,} rows)\n{'=' * 78}")
            print(frame.head(25).to_string(index=False))
            if len(frame) > 25:
                print(f"... {len(frame) - 25:,} more rows")
            print(f"-> {out_path.relative_to(cfg.ROOT)}")


if __name__ == "__main__":
    main()
