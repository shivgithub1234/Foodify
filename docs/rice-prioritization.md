# RICE prioritization

Scoring the product enhancements that came out of the funnel, cohort and RFM
analysis. Every item traces back to a number in `sql/out/`.

**RICE = (Reach × Impact × Confidence) ÷ Effort**

- **Reach** — users affected per quarter (from `dim_user.csv`, 1,000 registered
  / 986 active users in the simulated dataset, scaled to a quarter).
- **Impact** — 3 = massive, 2 = high, 1 = medium, 0.5 = low, 0.25 = minimal.
- **Confidence** — 100% when we have direct funnel evidence, 80% with
  supporting evidence, 50% for an informed guess.
- **Effort** — person-months across design, engineering and data.

## Scored backlog

| # | Enhancement | Evidence | Reach | Impact | Conf. | Effort | **RICE** |
|---|---|---|---|---|---|---|---|
| 1 | **Simplified one-page checkout** (EXP-02) | 25% of checkout-reaching sessions never order; COD completes at 66.5% vs 77.3% for UPI | 3,900 | 2.0 | 100% | 2.0 | **3,900** |
| 2 | **One-click reordering** (EXP-03) | 39% of buyers quiet 60+ days; Lapsed Diners at 132 days avg recency | 770 | 3.0 | 80% | 1.5 | **1,232** |
| 3 | **Persona-aware home feed** (EXP-01) | Only 54.3% of sessions reach a cart; Window Shoppers 13.6 sessions → 0.46 orders | 1,000 | 2.0 | 80% | 3.0 | **533** |
| 4 | **Dietary filter as a first-class profile setting** | Health-First Eaters are 7.5% of users but 100% plant-forward and reorder at 81.3% | 310 | 1.0 | 100% | 0.5 | **620** |
| 5 | **Dormancy win-back campaign** (day 14 / 30 / 60) | 195 Lapsed Diners holding 13.4% of revenue | 195 | 1.0 | 80% | 0.5 | **312** |
| 6 | **Saved-payment default + UPI-first ordering** | Wallet 72.9% and COD 66.5% completion vs 77.3% UPI | 2,200 | 0.5 | 100% | 0.5 | **2,200** |
| 7 | **Basket-builder nudge for Budget Bite-Sizers** | 211 users at a ₹139 average basket, 43.1% repeat rate | 211 | 1.0 | 50% | 1.0 | **106** |
| 8 | **Premium / family bundle SKUs** | Weekend Family Feasters are 9% of users but 18.6% of revenue at a ₹1,129 basket | 90 | 2.0 | 50% | 2.0 | **45** |
| 9 | **Delivery-time promise on the menu page** | 33.5 min average delivery, no in-product expectation set | 986 | 0.5 | 50% | 1.5 | **164** |

## Build order

Sorted by RICE, with a dependency correction:

1. **Simplified one-page checkout** (3,900) — highest score, and it lifts the
   conversion baseline every later item is measured against.
2. **Saved-payment default + UPI-first ordering** (2,200) — scores second and is
   half a person-month, but it touches the same checkout surface as #1, so it
   ships *inside* the #1 release rather than as a separate experiment arm.
3. **One-click reordering** (1,232) — the single biggest lever on the +15pp
   repeat-order target.
4. **Dietary filter in the profile** (620) — cheapest item on the list and a
   prerequisite for the persona-aware feed, since the feed needs a reliable
   dietary signal to rank on.
5. **Persona-aware home feed** (533) — the largest build; starts once #4 is
   collecting clean dietary preferences.
6. **Dormancy win-back campaign** (312) — pairs naturally with #3's reorder
   deep-link, so the push has somewhere worthwhile to land.
7. **Delivery-time promise** (164), **basket-builder nudge** (106),
   **premium bundles** (45) — parked. The last two rest on 50% confidence and
   want a validated persona read before they earn engineering time.

## What would change the ranking

- If **EXP-02** lands below +5pp, checkout friction is not primarily a form-length
  problem and #3 should be re-scored with payment-failure evidence instead.
- **Premium bundles** (#8) carry the most revenue per user of anything on the
  list. Its low score is driven by Reach (90 users). If Weekend Family Feasters
  grow past ~15% of the base, it moves into the top three.
- Confidence on #7 and #8 is the cheapest thing to buy: a round of user
  interviews against those two personas would move both from 50% to 80%.
