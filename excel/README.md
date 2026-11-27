# Excel — KPI workbook

`build_workbook.py` generates `foodify_kpis.xlsx` with openpyxl. The workbook is
not committed (it is a regenerable binary — see `.gitignore`); build it with:

```bash
python excel/build_workbook.py
```

It reads the query outputs in `../sql/out/`, so `python/run_sql.py` has to have
run first.

## Sheets

| Sheet | Source | Contents |
|---|---|---|
| **KPI Summary** | `08_kpi_summary.csv` | The headline scorecard — 20 metrics grouped into Volume, Revenue, Conversion, Retention and Operations, each with its unit and number format |
| **Funnel** | `03_funnel_analysis.csv` | The five funnel steps with step-to-step conversion, cumulative conversion and sessions lost, plus a **column chart** of sessions reaching each step |
| **Personas** | `07_persona_profile.csv` | One row per behavioural persona — size, engagement, order frequency, basket size, recency, plant-forward share, repeat rate and revenue share, plus a **bar chart** of revenue share |
| **Monthly Trend** | `09_monthly_kpis.csv` | New users, active users, sessions, orders, revenue, AOV and conversion by month, plus a **dual-axis line chart** (orders and buyers on the primary axis, conversion % on the secondary) |
| **RFM Detail** | `06_rfm_personas.csv` | One row per user with R/F/M quintile scores, engagement score and assigned persona, as a native Excel **table** (`RFMDetail`) so it can be filtered and pivoted directly |

## Formatting

- Headers in white on navy `#1F3864`, centred, wrapped and frozen
- Percentages as `0.0"%"`, currency as `#,##0`, ratios as `#,##0.00`
- Column widths auto-fitted from the first 200 rows of each column
- Every sheet carries a title and a source line naming the CSV it came from, so
  a stale workbook is obvious at a glance

## Rebuilding after a data change

The workbook has no formulas pointing at external files — it is written fresh on
every run. After regenerating data, re-run the pipeline in order:

```bash
python python/generate_data.py
python python/load_sqlite.py
python python/run_sql.py
python excel/build_workbook.py
```
