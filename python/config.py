"""Shared configuration for the Foodify product-analytics pipeline."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
SQL_DIR = ROOT / "sql"
SQL_OUT_DIR = SQL_DIR / "out"
PBI_EXPORT_DIR = ROOT / "powerbi" / "exports"
EXCEL_DIR = ROOT / "excel"

DB_PATH = DATA_DIR / "foodify.db"

RANDOM_SEED = 42

# The resume claim: ~50,000 simulated user events.
TARGET_EVENTS = 50_000
N_USERS = 1_000
N_RESTAURANTS = 180

ANALYSIS_START = dt.date(2026, 1, 1)
ANALYSIS_END = dt.date(2026, 11, 30)

CITIES = ["Bengaluru", "Delhi NCR", "Mumbai", "Hyderabad", "Pune", "Chennai"]
CUISINES = [
    "North Indian", "South Indian", "Chinese", "Italian", "Continental",
    "Biryani", "Healthy Bowls", "Desserts", "Street Food", "Thai",
]
DIETARY_PREFERENCES = ["non_vegetarian", "vegetarian", "vegan", "jain", "eggetarian"]
ACQUISITION_CHANNELS = ["organic", "paid_social", "referral", "app_store", "influencer"]
DEVICES = ["android", "ios", "web"]
PAYMENT_METHODS = ["upi", "card", "wallet", "cash_on_delivery", "net_banking"]
AGE_BANDS = ["18-24", "25-34", "35-44", "45-54", "55+"]

# Ordered funnel. Every session emits `session_start`; later steps are conditional.
FUNNEL_STEPS = [
    "session_start",
    "menu_view",
    "add_to_cart",
    "checkout_start",
    "order_placed",
]

# Latent behavioural personas used to *simulate* behaviour. The SQL in
# sql/04_rfm_segmentation.sql re-derives personas from the observed events only,
# so the two can be compared as a sanity check.
#
# sessions_per_month  : engagement
# p_cart              : P(add_to_cart | menu_view)
# p_checkout          : P(checkout_start | add_to_cart)
# p_order             : P(order_placed | checkout_start)  -> checkout friction lives here
# basket_mu           : log-normal mean of basket value (affordability)
# recency_bias        : >1 pushes activity towards the start of the window (churn)
PERSONAS = {
    "Loyal Foodie": dict(
        share=0.16, sessions_per_month=7.5, p_cart=0.62, p_checkout=0.80,
        p_order=0.86, basket_mu=6.35, basket_sigma=0.35, recency_bias=0.9,
        diet_weights=[0.52, 0.26, 0.06, 0.04, 0.12],
    ),
    "Weekend Family Feaster": dict(
        share=0.14, sessions_per_month=2.1, p_cart=0.58, p_checkout=0.78,
        p_order=0.84, basket_mu=7.05, basket_sigma=0.30, recency_bias=1.0,
        diet_weights=[0.46, 0.32, 0.04, 0.06, 0.12],
    ),
    "Budget Bite-Sizer": dict(
        share=0.20, sessions_per_month=5.4, p_cart=0.55, p_checkout=0.72,
        p_order=0.78, basket_mu=5.45, basket_sigma=0.28, recency_bias=1.0,
        diet_weights=[0.40, 0.38, 0.06, 0.06, 0.10],
    ),
    "Health-First Eater": dict(
        share=0.15, sessions_per_month=4.2, p_cart=0.50, p_checkout=0.76,
        p_order=0.82, basket_mu=6.15, basket_sigma=0.30, recency_bias=0.95,
        diet_weights=[0.04, 0.40, 0.34, 0.14, 0.08],
    ),
    "Window Shopper": dict(
        share=0.20, sessions_per_month=6.0, p_cart=0.46, p_checkout=0.34,
        p_order=0.22, basket_mu=5.80, basket_sigma=0.40, recency_bias=1.0,
        diet_weights=[0.44, 0.32, 0.08, 0.06, 0.10],
    ),
    "Lapsed Diner": dict(
        share=0.15, sessions_per_month=1.4, p_cart=0.52, p_checkout=0.70,
        p_order=0.76, basket_mu=6.00, basket_sigma=0.35, recency_bias=3.2,
        diet_weights=[0.46, 0.30, 0.08, 0.06, 0.10],
    ),
}


def ensure_dirs() -> None:
    for path in (DATA_DIR, SQL_OUT_DIR, PBI_EXPORT_DIR, EXCEL_DIR):
        path.mkdir(parents=True, exist_ok=True)
