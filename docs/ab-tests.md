# A/B testing plan

Three experiments, each aimed at one leak found in the funnel and cohort
analysis. All baselines come from `sql/out/` on the committed seed (`seed=42`);
re-running the pipeline with a different seed shifts them slightly.

## Baselines

| Metric | Baseline | Source |
|---|---|---|
| Session → order conversion | **27.4%** | `08_kpi_summary.csv` |
| Menu view → add to cart | 54.3% | `03_funnel_analysis.csv` |
| Add to cart → checkout start | 67.4% | `03_funnel_analysis.csv` |
| Checkout start → order placed | 75.0% | `03_funnel_analysis.csv` |
| Cart abandonment | 49.5% | `08_kpi_summary.csv` |
| Repeat order rate (2+ orders) | **71.7%** | `08_kpi_summary.csv` |
| Lapsed buyers (60+ days quiet) | 39.0% | `08_kpi_summary.csv` |
| Window Shoppers (never convert) | 21.5% of registered users | `07_persona_profile.csv` |

Programme targets: **+10pp session → order conversion** (27.4% → 37.4%) and
**+15pp repeat order rate** (71.7% → 86.7%).

---

## EXP-01 — Personalized recommendations on the home feed

| | |
|---|---|
| **Problem** | Only 54.3% of browsing sessions reach a cart. Window Shoppers average 13.6 sessions and 0.46 orders — they browse heavily and never commit, which reads as a discovery/relevance gap rather than a pricing one. |
| **Hypothesis** | If the home feed is ranked by each user's RFM persona, dietary preference and previously ordered cuisines instead of by global popularity, then more sessions will reach a cart, because users see food they already demonstrably buy. |
| **Change** | Control: popularity-ranked feed. Variant: persona-aware ranking (`dim_user.persona`, `dietary_preference`, `restaurants_tried`), with a "Because you ordered …" rail. |
| **Primary metric** | Session → order conversion |
| **Target lift** | **+10pp** (27.4% → 37.4%) |
| **Secondary metrics** | Menu view → cart rate, AOV, restaurants tried per user |
| **Guardrails** | Cuisine diversity per user (avoid filter-bubble collapse), average delivery time, discount cost per order |
| **Unit / split** | User-level, 50/50, sticky assignment by hashed `user_id` |
| **Segments to read separately** | Window Shopper, Health-First Eater (dietary relevance should matter most here) |
| **Duration** | 3 weeks, ~2,500 users per arm at 80% power for a 10pp absolute lift on a 27% base |

---

## EXP-02 — Simplified one-page checkout

| | |
|---|---|
| **Problem** | The worst single leg is checkout: 25% of sessions that reach `checkout_start` never place the order. `04_checkout_friction.sql` shows cash-on-delivery completing at **66.5%** against 77.3% for UPI, and Android at 73.3% against 77.3% on web. |
| **Hypothesis** | If address, slot and payment selection collapse from three screens into one page with the last-used values pre-filled, then checkout completion will rise, because the abandonment is driven by form length rather than by price. |
| **Change** | Control: three-step checkout. Variant: single page, saved address pre-selected, last-used payment method pre-selected, COD confirmation step removed. |
| **Primary metric** | Checkout start → order placed |
| **Target lift** | +10pp (75.0% → 85.0%), which carries session → order conversion to roughly 37% on its own |
| **Secondary metrics** | Time from `checkout_start` to `order_placed`, cart abandonment |
| **Guardrails** | Failed-payment rate, wrong-address support tickets, COD rejection rate |
| **Unit / split** | Session-level, 50/50 |
| **Segments to read separately** | Payment method (COD vs UPI), device (Android vs web) |
| **Duration** | 2 weeks — checkout traffic is the densest part of the funnel, so this reads fastest |

---

## EXP-03 — One-click reordering for lapsed and loyal users

| | |
|---|---|
| **Problem** | 39.0% of buyers have been quiet for 60+ days; Lapsed Diners average 132 days since their last order on 2.1 lifetime orders. Loyal Foodies already reorder from a narrow set (0.41 orders per session), so re-ordering is a repeated manual task for them. |
| **Hypothesis** | If a "Reorder" button on the home screen and in a 14-day-dormancy push replays the user's last basket in one tap, then repeat order rate will rise, because the reorder intent exists but the path to it is as long as a first-time order. |
| **Change** | Control: no reorder affordance. Variant: reorder card pinned to the home screen plus one dormancy push at day 14. |
| **Primary metric** | Repeat order rate (share of buyers with 2+ orders) |
| **Target lift** | **+15pp** (71.7% → 86.7%) |
| **Secondary metrics** | Orders per buyer, 60-day lapsed share, month-1 cohort retention |
| **Guardrails** | Push opt-out rate, AOV (a one-tap repeat basket may be smaller than a browsed one), cuisine diversity |
| **Unit / split** | User-level, 50/50, sticky |
| **Segments to read separately** | Lapsed Diner, Loyal Foodie, Budget Bite-Sizer |
| **Duration** | 6 weeks — repeat behaviour needs at least two purchase cycles to show up |

---

## Measurement notes

- **Sequencing.** EXP-02 ships first: it is the cheapest change, reads fastest,
  and it lifts the denominator that EXP-01 and EXP-03 are measured against.
  Running EXP-01 and EXP-02 simultaneously would confound the conversion
  metric, so EXP-01 starts only once EXP-02 has shipped and a new baseline is
  re-measured.
- **Analysis.** Two-proportion z-test on the primary metric, 95% confidence,
  one pre-registered interim look at 50% of planned sample with an
  O'Brien–Fleming spending boundary.
- **Novelty effects.** EXP-03's push notification is expected to spike in week
  one; the decision reads weeks 3–6 only.
- **Segment reads are directional.** Per-persona splits are not powered for
  significance at these sample sizes and are used to generate the next
  hypothesis, not to call the test.
