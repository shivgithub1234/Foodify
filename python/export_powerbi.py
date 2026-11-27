#!/usr/bin/env python3
"""Export a Power BI friendly star schema from the SQLite database.

Usage:
    python python/export_powerbi.py

Writes CSVs to powerbi/exports/. Point Power BI Desktop at that folder
("Get Data > Folder" or "Get Data > Text/CSV") and build the relationships
described in powerbi/README.md.
"""

from __future__ import annotations

import sqlite3

import pandas as pd

import config as cfg

# Fact and dimension tables ---------------------------------------------------
STAR_SCHEMA = {
    "dim_user": """
        SELECT user_id, signup_month, city, age_band, dietary_preference,
               acquisition_channel, device, persona, latent_persona,
               sessions, menu_views, carts, checkouts, active_days,
               frequency, monetary, avg_basket, avg_discount_pct,
               restaurants_tried, recency_days,
               r_score, f_score, m_score, engagement_score, rfm_total,
               orders_per_session
        FROM v_user_rfm
    """,
    "dim_restaurant": "SELECT * FROM restaurants",
    "fact_orders": """
        SELECT order_id, user_id, restaurant_id, order_date, order_month,
               item_count, gross_value, discount_pct, order_value,
               payment_method, device, delivery_minutes
        FROM orders
    """,
    "fact_sessions": """
        SELECT session_id, user_id, restaurant_id, session_date, session_month,
               payment_method, device,
               hit_menu, hit_cart, hit_checkout, hit_order, order_value
        FROM v_session_funnel
    """,
}

# Pre-aggregated tables, so the report pages stay simple ----------------------
AGGREGATES = {
    "funnel_steps": "03_funnel_analysis.sql",
    "checkout_friction": "04_checkout_friction.sql",
    "cohort_retention": "05_cohort_retention.sql",
    "persona_profile": "07_persona_profile.sql",
    "kpi_summary": "08_kpi_summary.sql",
    "monthly_kpis": "09_monthly_kpis.sql",
}


def build_dim_date(conn: sqlite3.Connection) -> pd.DataFrame:
    """A proper date dimension so Power BI time intelligence (DATEADD etc.) works."""
    span = pd.read_sql_query(
        "SELECT MIN(event_date) AS lo, MAX(event_date) AS hi FROM events", conn
    ).iloc[0]
    dates = pd.date_range(span["lo"], span["hi"], freq="D")
    return pd.DataFrame(
        {
            "date": dates.strftime("%Y-%m-%d"),
            "year": dates.year,
            "quarter": "Q" + dates.quarter.astype(str),
            "month_number": dates.month,
            "month_name": dates.strftime("%b"),
            "year_month": dates.strftime("%Y-%m"),
            "day_of_week": dates.strftime("%a"),
            "is_weekend": dates.day_of_week.isin([5, 6]).astype(int),
        }
    )


def main() -> None:
    cfg.ensure_dirs()
    if not cfg.DB_PATH.exists():
        raise SystemExit("data/foodify.db not found — run python/load_sqlite.py first")

    import run_sql  # reuses the multi-statement splitter

    with sqlite3.connect(cfg.DB_PATH) as conn:
        exports: dict[str, pd.DataFrame] = {
            name: pd.read_sql_query(sql, conn) for name, sql in STAR_SCHEMA.items()
        }
        exports["dim_date"] = build_dim_date(conn)
        for name, script in AGGREGATES.items():
            exports[name] = run_sql.run_script(conn, script)

    for name, frame in sorted(exports.items()):
        path = cfg.PBI_EXPORT_DIR / f"{name}.csv"
        frame.to_csv(path, index=False)
        print(f"  {path.relative_to(cfg.ROOT)}  ({len(frame):,} rows x {len(frame.columns)} cols)")

    print(f"\n{len(exports)} tables exported to {cfg.PBI_EXPORT_DIR.relative_to(cfg.ROOT)}/")
    print("Next: Power BI Desktop > Get Data > Folder, then follow powerbi/README.md")


if __name__ == "__main__":
    main()
