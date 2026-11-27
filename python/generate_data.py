#!/usr/bin/env python3
"""Generate the simulated Foodify dataset (~50,000 user events) as CSV files.

Usage:
    python python/generate_data.py [--events 50000] [--seed 42]

Writes to data/:
    users.csv        one row per registered user
    restaurants.csv  one row per restaurant (dimension table)
    events.csv       the clickstream: session_start -> menu_view -> add_to_cart
                     -> checkout_start -> order_placed
    orders.csv       one row per completed order (fact table)
"""

from __future__ import annotations

import argparse
import datetime as dt
import math

import numpy as np
import pandas as pd

import config as cfg


# --------------------------------------------------------------------------- #
# Dimensions
# --------------------------------------------------------------------------- #
def make_restaurants(rng: np.random.Generator) -> pd.DataFrame:
    n = cfg.N_RESTAURANTS
    cuisine = rng.choice(cfg.CUISINES, size=n)
    price_band = rng.choice(["budget", "mid", "premium"], size=n, p=[0.42, 0.40, 0.18])
    return pd.DataFrame(
        {
            "restaurant_id": [f"R{i:04d}" for i in range(1, n + 1)],
            "restaurant_name": [f"{c} House {i}" for i, c in enumerate(cuisine, start=1)],
            "cuisine": cuisine,
            "city": rng.choice(cfg.CITIES, size=n),
            "price_band": price_band,
            "is_pure_veg": np.where(
                np.isin(cuisine, ["Healthy Bowls", "South Indian", "Desserts"]),
                rng.random(n) < 0.55,
                rng.random(n) < 0.18,
            ).astype(int),
            "avg_rating": np.round(rng.normal(4.1, 0.33, size=n).clip(2.6, 5.0), 2),
        }
    )


def make_users(rng: np.random.Generator) -> pd.DataFrame:
    n = cfg.N_USERS
    names = list(cfg.PERSONAS)
    shares = np.array([cfg.PERSONAS[p]["share"] for p in names], dtype=float)
    shares /= shares.sum()
    personas = rng.choice(names, size=n, p=shares)

    # Signup dates are skewed towards the start of the window so that later
    # cohorts still have a few months of observable retention.
    window_days = (cfg.ANALYSIS_END - cfg.ANALYSIS_START).days
    offsets = (rng.beta(1.6, 2.4, size=n) * window_days).astype(int)
    signup_dates = [cfg.ANALYSIS_START + dt.timedelta(days=int(d)) for d in offsets]

    diets = [
        rng.choice(cfg.DIETARY_PREFERENCES, p=cfg.PERSONAS[p]["diet_weights"])
        for p in personas
    ]

    return pd.DataFrame(
        {
            "user_id": [f"U{i:05d}" for i in range(1, n + 1)],
            "signup_date": [d.isoformat() for d in signup_dates],
            "signup_month": [d.strftime("%Y-%m") for d in signup_dates],
            "city": rng.choice(cfg.CITIES, size=n),
            "age_band": rng.choice(cfg.AGE_BANDS, size=n, p=[0.22, 0.38, 0.22, 0.12, 0.06]),
            "dietary_preference": diets,
            "acquisition_channel": rng.choice(
                cfg.ACQUISITION_CHANNELS, size=n, p=[0.34, 0.26, 0.16, 0.14, 0.10]
            ),
            "device": rng.choice(cfg.DEVICES, size=n, p=[0.56, 0.32, 0.12]),
            "latent_persona": personas,
        }
    )


# --------------------------------------------------------------------------- #
# Clickstream
# --------------------------------------------------------------------------- #
def _session_timestamps(
    rng: np.random.Generator, signup: dt.date, n_sessions: int, recency_bias: float
) -> list[dt.datetime]:
    """Session start times between signup and the end of the analysis window."""
    span = (cfg.ANALYSIS_END - signup).days
    if span <= 0 or n_sessions <= 0:
        return []
    # recency_bias > 1 concentrates sessions early in the user's lifetime,
    # which produces lapsed / churned users.
    frac = rng.beta(1.0, recency_bias, size=n_sessions)
    out = []
    for f in frac:
        day = signup + dt.timedelta(days=int(f * span))
        # Meal-time bimodality: lunch around 13:00, dinner around 20:00.
        hour = rng.normal(13, 1.4) if rng.random() < 0.38 else rng.normal(20, 1.6)
        hour = float(np.clip(hour, 7, 23.9))
        out.append(
            dt.datetime.combine(day, dt.time()) + dt.timedelta(
                hours=hour, minutes=float(rng.integers(0, 60))
            )
        )
    return sorted(out)


def _build_session(
    rng: np.random.Generator,
    user: pd.Series,
    persona: dict,
    session_id: str,
    started_at: dt.datetime,
    restaurants: pd.DataFrame,
) -> tuple[list[dict], dict | None]:
    """Walk one session down the funnel. Returns (events, order_or_None)."""
    rest = restaurants.iloc[int(rng.integers(0, len(restaurants)))]
    device = user["device"]
    payment = rng.choice(cfg.PAYMENT_METHODS, p=[0.44, 0.22, 0.14, 0.14, 0.06])
    discount_pct = int(rng.choice([0, 5, 10, 15, 20, 30], p=[0.34, 0.16, 0.20, 0.14, 0.10, 0.06]))

    events: list[dict] = []
    clock = started_at

    def emit(event_type: str, item_count: int = 0, value: float = 0.0) -> None:
        nonlocal clock
        events.append(
            {
                "user_id": user["user_id"],
                "session_id": session_id,
                "event_ts": clock.strftime("%Y-%m-%d %H:%M:%S"),
                "event_date": clock.date().isoformat(),
                "event_type": event_type,
                "restaurant_id": rest["restaurant_id"],
                "item_count": item_count,
                "event_value": round(value, 2),
                "discount_pct": discount_pct,
                "payment_method": payment,
                "device": device,
            }
        )
        clock += dt.timedelta(seconds=int(rng.integers(20, 240)))

    emit("session_start")

    # 1-4 menu views per session.
    for _ in range(int(rng.integers(1, 5))):
        emit("menu_view")

    if rng.random() >= persona["p_cart"]:
        return events, None

    item_count = int(np.clip(rng.poisson(2.2) + 1, 1, 9))
    basket = float(np.exp(rng.normal(persona["basket_mu"], persona["basket_sigma"])))
    emit("add_to_cart", item_count, basket)

    if rng.random() >= persona["p_checkout"]:
        return events, None

    # Cash-on-delivery and the long address form add friction at checkout.
    checkout_penalty = 0.88 if payment == "cash_on_delivery" else 1.0
    emit("checkout_start", item_count, basket)

    if rng.random() >= persona["p_order"] * checkout_penalty:
        return events, None

    net_value = basket * (1 - discount_pct / 100.0)
    emit("order_placed", item_count, net_value)

    order = {
        "order_id": session_id.replace("S", "O"),
        "user_id": user["user_id"],
        "session_id": session_id,
        "order_ts": events[-1]["event_ts"],
        "order_date": events[-1]["event_date"],
        "order_month": events[-1]["event_date"][:7],
        "restaurant_id": rest["restaurant_id"],
        "item_count": item_count,
        "gross_value": round(basket, 2),
        "discount_pct": discount_pct,
        "order_value": round(net_value, 2),
        "payment_method": payment,
        "device": device,
        "delivery_minutes": int(np.clip(rng.normal(34, 9), 12, 95)),
    }
    return events, order


def make_events(
    rng: np.random.Generator,
    users: pd.DataFrame,
    restaurants: pd.DataFrame,
    target_events: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Simulate sessions for every user, then keep whole sessions up to the budget."""
    sessions: list[tuple[list[dict], dict | None]] = []

    for _, user in users.iterrows():
        persona = cfg.PERSONAS[user["latent_persona"]]
        signup = dt.date.fromisoformat(user["signup_date"])
        months = max((cfg.ANALYSIS_END - signup).days, 0) / 30.44
        expected = persona["sessions_per_month"] * months
        n_sessions = int(rng.poisson(max(expected, 0.05)))
        for i, ts in enumerate(
            _session_timestamps(rng, signup, n_sessions, persona["recency_bias"]), start=1
        ):
            sid = f"S{user['user_id'][1:]}{i:04d}"
            sessions.append(_build_session(rng, user, persona, sid, ts, restaurants))

    # Sessions are independent units, so trimming to the event budget means
    # dropping whole sessions rather than truncating anyone's funnel.
    order_idx = rng.permutation(len(sessions))
    kept_events: list[dict] = []
    kept_orders: list[dict] = []
    used = 0
    for i in order_idx:
        evts, order = sessions[i]
        if used + len(evts) > target_events:
            continue
        kept_events.extend(evts)
        if order is not None:
            kept_orders.append(order)
        used += len(evts)
        if used == target_events:
            break

    events = pd.DataFrame(kept_events).sort_values("event_ts").reset_index(drop=True)
    events.insert(0, "event_id", [f"E{i:07d}" for i in range(1, len(events) + 1)])

    kept_sessions = set(events["session_id"])
    orders = (
        pd.DataFrame(kept_orders)
        .query("session_id in @kept_sessions")
        .sort_values("order_ts")
        .reset_index(drop=True)
    )
    return events, orders


# --------------------------------------------------------------------------- #
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=int, default=cfg.TARGET_EVENTS)
    parser.add_argument("--seed", type=int, default=cfg.RANDOM_SEED)
    args = parser.parse_args()

    cfg.ensure_dirs()
    rng = np.random.default_rng(args.seed)

    restaurants = make_restaurants(rng)
    users = make_users(rng)
    events, orders = make_events(rng, users, restaurants, args.events)

    # Only users with at least one event are "active"; keep the full user table
    # so that funnel drop-off and never-ordered users stay visible.
    outputs = {
        "users.csv": users,
        "restaurants.csv": restaurants,
        "events.csv": events,
        "orders.csv": orders,
    }
    for name, frame in outputs.items():
        path = cfg.DATA_DIR / name
        frame.to_csv(path, index=False)
        print(f"  wrote {path.relative_to(cfg.ROOT)}  ({len(frame):,} rows)")

    print(
        f"\nevents: {len(events):,} | orders: {len(orders):,} | "
        f"users with events: {events['user_id'].nunique():,} / {len(users):,}"
    )
    print("event mix:")
    for event_type in cfg.FUNNEL_STEPS:
        n = int((events["event_type"] == event_type).sum())
        print(f"  {event_type:<16} {n:>7,}")


if __name__ == "__main__":
    main()
