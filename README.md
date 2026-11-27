# Foodify — product analytics for a digital food-ordering platform

An end-to-end product analytics project on a simulated food-delivery app:
generate 50,000 user events, analyse them in SQL, segment users into six
behavioural personas, and turn the findings into experiments and a prioritized
product backlog.

The point of the repo is the **analysis chain**, not the app: clickstream →
funnel / cohort / RFM in SQL → KPI dashboards → experiment design → RICE-ranked
requirements.

```
  python/           sql/                 excel/     powerbi/   figma/   docs/
  generate 50k  →   funnel, cohort,  →   KPI     →  dashboard  wire-    A/B tests
  events, load      RFM, 6 personas      workbook   model +    frames   + RICE
  into SQLite                                       DAX
```

## The six behavioural personas

Segmented on purchase **frequency**, **affordability** (basket size), **dietary
preference** and **engagement** (sessions and browse-to-order efficiency). The
rules live in `sql/02_views.sql` (`v_user_rfm`); the profile table is
`sql/07_persona_profile.sql`.

| Persona | Share | Defined by | Avg basket | Avg orders | What it needs |
|---|---|---|---|---|---|
| **Loyal Foodie** | 21.4% | High frequency and high engagement | ₹423 | 7.8 | Keep them — one-click reorder, early access |
| **Budget Bite-Sizer** | 21.1% | Frequent but small, discount-led baskets | ₹139 | 1.5 | Basket-builder nudges, value bundles |
| **Window Shopper** | 21.5% | Browses heavily, almost never converts | ₹146 | 0.5 | Relevance and a shorter checkout |
| **Lapsed Diner** | 19.5% | Has ordered, quiet 75+ days — churn risk | ₹481 | 2.1 | Win-back push, one-tap reorder |
| **Weekend Family Feaster** | 9.0% | Infrequent, premium ₹700+ baskets | ₹1,129 | 2.6 | Family bundles, scheduled slots |
| **Health-First Eater** | 7.5% | Vegan / jain / vegetarian, steady mid-value | ₹430 | 2.8 | First-class dietary filters |

Shares and figures are from the committed seed (`seed=42`). The two groups that
carry the product story: **Loyal Foodies are 21% of users but 53% of revenue**,
while **Window Shoppers are 21.5% of users and 2.5% of revenue** — engagement
without conversion, which is a funnel problem rather than a demand problem.

## What the analysis found

| Finding | Number | Where |
|---|---|---|
| Session → order conversion | **27.4%** | `sql/08_kpi_summary.sql` |
| Menu view → cart | 54.3% (−45.7% drop) | `sql/03_funnel_analysis.sql` |
| Cart → checkout | 67.4% (−32.6%) | `sql/03_funnel_analysis.sql` |
| **Checkout → order** | **75.0% (−25.0%)** ← worst leg | `sql/03_funnel_analysis.sql` |
| Cash-on-delivery checkout completion | 66.5% vs 77.3% for UPI | `sql/04_checkout_friction.sql` |
| Repeat order rate (2+ orders) | 71.7% | `sql/08_kpi_summary.sql` |
| Buyers quiet for 60+ days | 39.0% | `sql/08_kpi_summary.sql` |

Three things follow: **checkout friction** (a quarter of users who reach checkout
never order, and COD is 11pp worse than UPI), **churn** (two in five buyers have
gone quiet), and a **product adoption gap** (Window Shoppers browse 13.6 times
per 0.46 orders).

Each maps to one experiment in [`docs/ab-tests.md`](docs/ab-tests.md), targeting
**+10pp conversion** and **+15pp repeat-order rate**, and to a RICE-scored
backlog in [`docs/rice-prioritization.md`](docs/rice-prioritization.md).

## Tool stack

| Tool | Used for | Where |
|---|---|---|
| **Python** | Event simulation, SQLite loading, star-schema export | [`python/`](python/) |
| **SQL** | Schema, views, funnel, cohort retention, RFM segmentation, KPIs | [`sql/`](sql/) |
| **Excel** | Five-sheet KPI workbook with charts and a filterable RFM table | [`excel/`](excel/) |
| **Power BI** | Five-page dashboard — model, DAX measures, page specs | [`powerbi/`](powerbi/) |
| **Figma** | Wireframes and a clickable prototype for the three experiments | [`figma/`](figma/) |

## How to run

Requires Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Then run the pipeline in order:

```bash
python python/generate_data.py
```
Simulates 1,000 users, 180 restaurants and exactly 50,000 clickstream events
into `data/*.csv`. Deterministic for a given `--seed` (default 42);
`--events N` changes the budget.

```bash
python python/load_sqlite.py
```
Applies `sql/01_schema.sql` (DDL + indexes) and `sql/02_views.sql` (the
`v_session_funnel` and `v_user_rfm` views), then bulk-loads the CSVs into
`data/foodify.db`.

```bash
python python/run_sql.py
```
Runs the seven analysis scripts, prints each result and writes it to
`sql/out/*.csv`. Pass script numbers to run a subset, e.g. `python python/run_sql.py 03 07`.

```bash
python excel/build_workbook.py
```
Builds `excel/foodify_kpis.xlsx` — five sheets, three charts, one Excel table.

```bash
python python/export_powerbi.py
```
Writes the eleven star-schema CSVs to `powerbi/exports/`. Then open Power BI
Desktop and follow [`powerbi/README.md`](powerbi/README.md) to build the report.

All four steps in one go:

```bash
python python/generate_data.py && python python/load_sqlite.py && python python/run_sql.py && python excel/build_workbook.py && python python/export_powerbi.py
```

## Repository layout

```
foodify/
├── python/
│   ├── config.py              paths, persona simulation parameters, constants
│   ├── generate_data.py       simulates users, restaurants, 50k events, orders
│   ├── load_sqlite.py         applies DDL + views, bulk-loads the CSVs
│   ├── run_sql.py             runs the analysis scripts, writes sql/out/
│   └── export_powerbi.py      exports the star schema to powerbi/exports/
├── sql/
│   ├── 01_schema.sql          DDL: users, restaurants, events, orders + indexes
│   ├── 02_views.sql           v_session_funnel, v_user_rfm (RFM + personas)
│   ├── 03_funnel_analysis.sql view → cart → checkout → order
│   ├── 04_checkout_friction.sql  completion by payment method and device
│   ├── 05_cohort_retention.sql   signup cohort × months since signup
│   ├── 06_rfm_personas.sql    per-user RFM scores and assigned persona
│   ├── 07_persona_profile.sql the six-persona summary table
│   ├── 08_kpi_summary.sql     headline KPI scorecard
│   └── 09_monthly_kpis.sql    monthly trend
├── excel/
│   ├── build_workbook.py      openpyxl workbook builder
│   └── README.md              what lives on each sheet
├── powerbi/
│   ├── exports/               star-schema CSVs (committed)
│   └── README.md              model, relationships, DAX, five page specs
├── figma/
│   └── README.md              wireframe and prototype structure
├── docs/
│   ├── ab-tests.md            three experiments, baselines, targets, guardrails
│   └── rice-prioritization.md RICE-scored backlog and build order
├── data/                      generated CSVs and foodify.db (gitignored)
└── requirements.txt
```

## Notes on the data

- The data is **simulated, not real**. Each user is assigned a latent persona in
  `python/config.py` that drives their session rate, funnel probabilities and
  basket distribution.
- The SQL in `sql/02_views.sql` re-derives personas **from the observed events
  only**. The latent persona is carried through purely so the rules can be
  scored against it — `rule_match_pct` in `sql/07_persona_profile.sql` reports
  that agreement, and it is deliberately well below 100%: the rules are
  behavioural thresholds, not a recovered ground truth.
- Checkout friction is simulated explicitly: cash-on-delivery sessions carry a
  12% completion penalty, which is what `sql/04_checkout_friction.sql` picks up.
- `data/`, `sql/out/` and `excel/*.xlsx` are gitignored — they all regenerate
  from the five commands above. `powerbi/exports/` **is** committed, so the star
  schema can be read (or opened in Power BI) without running the pipeline first.
