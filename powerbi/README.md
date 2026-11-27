# Power BI — KPI dashboard

No `.pbix` binary is committed (it is a large, unreviewable binary). Instead,
`python/export_powerbi.py` writes a clean star schema to `exports/` and this
file documents the model, the measures and the report pages precisely enough to
rebuild the dashboard from scratch in about 20 minutes.

## 1. Load the data

```
Power BI Desktop > Get Data > Folder > powerbi/exports > Combine & Load
```

Or load the eleven CSVs individually via **Get Data > Text/CSV**. Set
`dim_date[date]`, `fact_orders[order_date]` and `fact_sessions[session_date]` to
**Date** type, and all `*_pct` columns to **Decimal Number**.

## 2. Model (star schema)

```
                    dim_date
                       │ date
                       │
   dim_user ───────────┼─────────── dim_restaurant
    user_id            │             restaurant_id
       │               │                  │
       ├────── fact_orders ───────────────┤
       │        order_date                │
       └────── fact_sessions ─────────────┘
                session_date
```

| Table | Rows | Grain | Role |
|---|---|---|---|
| `dim_date` | 328 | one day | Date dimension — mark as the date table |
| `dim_user` | 1,000 | one user | Persona, RFM scores, lifetime facts |
| `dim_restaurant` | 180 | one restaurant | Cuisine, city, price band, veg flag |
| `fact_orders` | 2,931 | one order | Revenue, items, discount, delivery time |
| `fact_sessions` | 10,682 | one session | Funnel step flags |
| `funnel_steps` | 5 | one funnel step | Pre-aggregated funnel |
| `checkout_friction` | 15 | payment × device | Pre-aggregated checkout completion |
| `cohort_retention` | 65 | cohort × month offset | Pre-aggregated retention matrix |
| `persona_profile` | 6 | one persona | Pre-aggregated persona summary |
| `kpi_summary` | 20 | one KPI | Scorecard, long format |
| `monthly_kpis` | 11 | one month | Trend table |

### Relationships

| From | To | Cardinality | Direction |
|---|---|---|---|
| `dim_user[user_id]` | `fact_orders[user_id]` | 1 : * | Single |
| `dim_user[user_id]` | `fact_sessions[user_id]` | 1 : * | Single |
| `dim_restaurant[restaurant_id]` | `fact_orders[restaurant_id]` | 1 : * | Single |
| `dim_restaurant[restaurant_id]` | `fact_sessions[restaurant_id]` | 1 : * | Single |
| `dim_date[date]` | `fact_orders[order_date]` | 1 : * | Single |
| `dim_date[date]` | `fact_sessions[session_date]` | 1 : * | Single (inactive) |

Only one date relationship can be active. Keep `fact_orders` active and reach
`fact_sessions` by date with `USERELATIONSHIP` where a session trend is needed.

Mark `dim_date` as the date table (**Table tools > Mark as date table**) so the
time-intelligence measures below work.

## 3. Measures (DAX)

Put these in a dedicated `_Measures` table (**Home > Enter data**, one empty table).

### Volume and revenue

```dax
Orders = COUNTROWS ( fact_orders )

Sessions = COUNTROWS ( fact_sessions )

Active Users = DISTINCTCOUNT ( fact_sessions[user_id] )

Buyers = DISTINCTCOUNT ( fact_orders[user_id] )

Revenue = SUM ( fact_orders[order_value] )

AOV = DIVIDE ( [Revenue], [Orders] )

ARPU = DIVIDE ( [Revenue], [Active Users] )

Avg Items per Order = AVERAGE ( fact_orders[item_count] )

Avg Discount % = AVERAGE ( fact_orders[discount_pct] )
```

### Funnel

```dax
Sessions w Cart     = CALCULATE ( [Sessions], fact_sessions[hit_cart] = 1 )
Sessions w Checkout = CALCULATE ( [Sessions], fact_sessions[hit_checkout] = 1 )
Sessions w Order    = CALCULATE ( [Sessions], fact_sessions[hit_order] = 1 )

Conversion % = DIVIDE ( [Sessions w Order], [Sessions] ) * 100

Cart Abandonment % =
DIVIDE ( [Sessions w Cart] - [Sessions w Order], [Sessions w Cart] ) * 100

Checkout Completion % =
DIVIDE ( [Sessions w Order], [Sessions w Checkout] ) * 100

-- Step-to-step conversion for the funnel visual, driven by funnel_steps[step_no]
Step Conversion % =
VAR ThisStep = SELECTEDVALUE ( funnel_steps[step_no] )
VAR ThisN    = SELECTEDVALUE ( funnel_steps[sessions] )
VAR PrevN    =
    CALCULATE (
        MAX ( funnel_steps[sessions] ),
        ALL ( funnel_steps ),
        funnel_steps[step_no] = ThisStep - 1
    )
RETURN DIVIDE ( ThisN, PrevN ) * 100
```

### Retention and churn

```dax
Repeat Buyers =
CALCULATE ( DISTINCTCOUNT ( dim_user[user_id] ), dim_user[frequency] >= 2 )

Repeat Order Rate % = DIVIDE ( [Repeat Buyers], [Buyers] ) * 100

Lapsed Buyers =
CALCULATE (
    DISTINCTCOUNT ( dim_user[user_id] ),
    dim_user[frequency] > 0,
    dim_user[recency_days] >= 60
)

Lapsed Buyer % = DIVIDE ( [Lapsed Buyers], [Buyers] ) * 100

Retention % = AVERAGE ( cohort_retention[retention_pct] )

-- Month-over-month revenue growth, needs dim_date marked as the date table
Revenue MoM % =
VAR Prev = CALCULATE ( [Revenue], DATEADD ( dim_date[date], -1, MONTH ) )
RETURN DIVIDE ( [Revenue] - Prev, Prev ) * 100
```

### Persona and experiment framing

```dax
Persona Users = DISTINCTCOUNT ( dim_user[user_id] )

Persona Revenue Share % =
DIVIDE ( [Revenue], CALCULATE ( [Revenue], ALL ( dim_user[persona] ) ) ) * 100

Avg RFM Score = AVERAGE ( dim_user[rfm_total] )

-- Targets from docs/ab-tests.md, for the gap visuals on the Experiments page
Target Conversion % = 37.4
Target Repeat Rate % = 86.7

Conversion Gap pp = [Target Conversion %] - [Conversion %]
Repeat Rate Gap pp = [Target Repeat Rate %] - [Repeat Order Rate %]
```

## 4. Report pages

### Page 1 — Executive KPIs
- **Cards:** Revenue, Orders, AOV, Active Users, Conversion %, Repeat Order Rate %
- **Line + column combo:** `monthly_kpis[month]` on the axis, Revenue as columns,
  Conversion % on the secondary axis
- **KPI visual:** Revenue with `Revenue MoM %` as the trend indicator
- **Slicers:** `dim_date[year_month]`, `dim_user[city]`, `dim_user[persona]`
- **Table:** `kpi_summary` grouped by `metric_group` — the same scorecard as the
  Excel KPI sheet, so the two never disagree

### Page 2 — Funnel
- **Funnel visual:** `funnel_steps[funnel_step]` by `funnel_steps[sessions]`
- **Column chart:** `Step Conversion %` by step, with a reference line at 75%
- **Matrix:** `checkout_friction` — payment method on rows, device on columns,
  `checkout_completion_pct` as values, conditional-formatted red → green
- **Card:** Cart Abandonment %
- **Takeaway text box:** the cart → checkout → order legs lose 32.6% then 25.0%

### Page 3 — Retention
- **Matrix (the cohort triangle):** `cohort_retention[cohort_month]` on rows,
  `months_since_signup` on columns, `retention_pct` as values, background
  conditional formatting
- **Line chart:** average retention curve by `months_since_signup`
- **Cards:** Repeat Order Rate %, Lapsed Buyer %
- **Scatter:** `dim_user[recency_days]` against `dim_user[frequency]`, bubbles
  sized by `monetary` and coloured by `persona`

### Page 4 — Personas
- **Table:** `persona_profile`, all six rows, with data bars on `revenue_share_pct`
- **Stacked bar:** user share vs revenue share per persona (the disproportion is
  the story: Loyal Foodies are 21% of users and 53% of revenue)
- **Matrix:** persona × `dietary_preference`, counting users
- **Scatter:** `avg_orders` against `avg_basket`, bubbles sized by `users` — the
  six personas separate visibly on these two axes
- **Slicer:** `dim_user[acquisition_channel]`

### Page 5 — Experiments
- **Gauge visuals:** Conversion % against `Target Conversion %`, Repeat Order
  Rate % against `Target Repeat Rate %`
- **Cards:** `Conversion Gap pp`, `Repeat Rate Gap pp`
- **Table:** the three experiments with hypothesis, primary metric, baseline and
  target, transcribed from `docs/ab-tests.md`
- **Table:** the RICE backlog from `docs/rice-prioritization.md`, sorted by score

## 5. Refresh

```bash
python python/generate_data.py      # optional: new seed
python python/load_sqlite.py
python python/run_sql.py
python python/export_powerbi.py     # rewrites powerbi/exports/*.csv
```

Then **Home > Refresh** in Power BI Desktop. The CSV filenames and column names
are stable, so a refresh never needs the model rebuilt.

## Formatting conventions

- Theme: dark navy `#1F3864` accent on a light canvas, matching the Excel workbook
- All `*_pct` measures formatted to one decimal place with a `%` suffix
- Revenue in whole units with a thousands separator
- Every page carries a title and a one-line "so what" text box — the dashboard is
  meant to be read without a presenter
