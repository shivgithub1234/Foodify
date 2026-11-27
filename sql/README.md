# SQL

Written for **SQLite** (the engine `python/load_sqlite.py` builds). The scripts
use only standard SQL plus window functions (`NTILE`, `LAG`, `FIRST_VALUE`), so
they port to Postgres or BigQuery with minimal changes — the exceptions are
`JULIANDAY` for date arithmetic and `SUBSTR` on `YYYY-MM` strings for the cohort
index, both of which stand in for a `DATEDIFF`.

| Script | Applied by | Grain | Purpose |
|---|---|---|---|
| `01_schema.sql` | `load_sqlite.py` | — | DDL: four tables + indexes |
| `02_views.sql` | `load_sqlite.py` | — | `v_session_funnel` (one row per session), `v_user_rfm` (one row per user: RFM quintiles, engagement, persona) |
| `03_funnel_analysis.sql` | `run_sql.py` | funnel step | Step-to-step and cumulative conversion, drop-off |
| `04_checkout_friction.sql` | `run_sql.py` | payment × device | Checkout completion, to locate the friction |
| `05_cohort_retention.sql` | `run_sql.py` | cohort × month offset | Signup-cohort repeat-order retention |
| `06_rfm_personas.sql` | `run_sql.py` | user | Per-user R/F/M scores and assigned persona |
| `07_persona_profile.sql` | `run_sql.py` | persona | The six-persona summary, incl. `rule_match_pct` |
| `08_kpi_summary.sql` | `run_sql.py` | KPI | Headline scorecard in long format |
| `09_monthly_kpis.sql` | `run_sql.py` | month | Monthly trend |

## Running them

Through the Python runner (prints results and writes `out/*.csv`):

```bash
python python/run_sql.py          # all analysis scripts
python python/run_sql.py 03 07    # just the funnel and the persona profile
```

Or directly, if you have the `sqlite3` CLI:

```bash
sqlite3 -header -column data/foodify.db < sql/03_funnel_analysis.sql
```

The two view definitions in `02_views.sql` are applied at load time, so any
script that reads `v_session_funnel` or `v_user_rfm` works against a freshly
loaded database with no setup.

## The RFM scoring convention

- **Recency** is scored `ORDER BY recency_days DESC`, so a recent order earns a
  **5** and a stale one a **1**.
- **Frequency** and **Monetary** are scored ascending, so more and bigger earn a 5.
- Quintiles are computed over **purchasers only**; users who never ordered score
  **0** on all three rather than being forced into a quintile.
- **Engagement** is a separate `NTILE(5)` over session count across all users.
