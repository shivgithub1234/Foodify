# Figma — wireframes and prototype

Low-fidelity wireframes and a clickable prototype for the three prioritized
enhancements, so each experiment in [`../docs/ab-tests.md`](../docs/ab-tests.md)
has a concrete control and variant to build against.

**Prototype link:** `https://www.figma.com/file/<FILE_KEY>/foodify-product-analytics`
*(placeholder — replace with the published prototype URL)*

## File structure

```
Foodify / Product Analytics
├── 00 Cover
├── 01 Personas              six persona cards, one per behavioural segment
├── 02 Current State         control screens, annotated with funnel drop-off
├── 03 EXP-01 Recommendations
├── 04 EXP-02 Checkout
├── 05 EXP-03 Reordering
├── 06 Dashboard Wireframe   Power BI page layouts, sketched before building
└── 07 Components            shared design-system pieces
```

## Pages

### 01 Personas
One card per persona — name, share of users, average basket, order frequency,
recency and the one product change that targets it. Figures are read straight
from `sql/out/07_persona_profile.csv`, so the cards stay anchored to the data
rather than to invented archetypes.

### 02 Current State (control)
Today's flow — home feed → restaurant menu → cart → 3-step checkout → confirmation.
Each screen is annotated with its measured drop-off from
`sql/out/03_funnel_analysis.csv`:

- Home feed → menu view: no measurable loss
- Menu view → add to cart: **−45.7%**
- Add to cart → checkout: **−32.6%**
- Checkout → order: **−25.0%** ← the leg EXP-02 attacks

### 03 EXP-01 — Personalized recommendations (variant)
- Home feed reorganised into persona-aware rails: "Because you ordered …",
  "Fits your dietary preference", "Popular near you"
- Dietary-preference chip shown persistently in the header
- Empty state for new users with no order history (popularity fallback)

### 04 EXP-02 — Simplified checkout (variant)
- Control: three screens (address → slot → payment)
- Variant: one page, with saved address and last-used payment pre-selected and
  the separate COD confirmation step removed
- Error states: payment failure, address out of delivery range
- COD-specific variant, since COD completes 11pp below UPI

### 05 EXP-03 — One-click reordering (variant)
- "Reorder" card pinned to the top of the home screen showing the last basket
- One-tap confirm sheet with a 10-second edit window before the order commits
- Day-14 dormancy push and the deep-link it opens into
- Lapsed-user variant: reorder card plus a win-back offer

### 06 Dashboard wireframe
Page-level layouts for the Power BI report (Executive KPIs, Funnel, Retention,
Personas, Experiments) sketched before building, so the DAX measures in
[`../powerbi/README.md`](../powerbi/README.md) were written against an agreed
layout rather than retrofitted to one.

### 07 Components
Auto-layout components reused across the pages: persona card, KPI tile, funnel
step bar, experiment annotation callout, mobile app frame (375 × 812).

## Handoff notes

- Frames are built at 375 × 812 (iPhone 13 mini) — Android is 56% of the
  simulated user base, but the narrower frame is the tighter constraint.
- Every variant frame is named `EXP-0n / <screen> / variant` and its control
  `EXP-0n / <screen> / control`, so the experiment spec and the design file use
  one vocabulary.
- Annotations carry the metric name used in `sql/`, not a paraphrase, so a
  developer reading the frame and an analyst reading the query mean the same
  thing.
