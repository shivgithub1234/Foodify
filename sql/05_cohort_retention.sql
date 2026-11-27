-- ---------------------------------------------------------------------------
-- Foodify — cohort retention
--
-- Question: of the users who signed up in month M, what share placed an order
-- in month M+n?
--
-- Grain: one row per (signup cohort, months since signup).
-- `cohort_users` is the denominator, so the month_0 column is activation and
-- every later column is repeat-order retention.
--
-- months_since_signup is computed as a month index (year*12 + month) because
-- SQLite has no DATEDIFF.
-- ---------------------------------------------------------------------------

WITH cohorts AS (
    SELECT
        u.user_id,
        u.signup_month                                    AS cohort_month,
        CAST(SUBSTR(u.signup_month, 1, 4) AS INTEGER) * 12
            + CAST(SUBSTR(u.signup_month, 6, 2) AS INTEGER) AS cohort_index
    FROM users AS u
),

cohort_sizes AS (
    SELECT cohort_month, COUNT(*) AS cohort_users
    FROM cohorts
    GROUP BY cohort_month
),

order_months AS (
    -- One row per user per month in which they ordered at least once.
    SELECT DISTINCT
        o.user_id,
        CAST(SUBSTR(o.order_month, 1, 4) AS INTEGER) * 12
            + CAST(SUBSTR(o.order_month, 6, 2) AS INTEGER) AS order_index
    FROM orders AS o
),

activity AS (
    SELECT
        c.cohort_month,
        om.order_index - c.cohort_index AS months_since_signup,
        COUNT(DISTINCT c.user_id)       AS retained_users
    FROM cohorts AS c
    JOIN order_months AS om ON om.user_id = c.user_id
    WHERE om.order_index >= c.cohort_index
    GROUP BY c.cohort_month, months_since_signup
)

SELECT
    a.cohort_month,
    s.cohort_users,
    a.months_since_signup,
    a.retained_users,
    ROUND(100.0 * a.retained_users / NULLIF(s.cohort_users, 0), 1) AS retention_pct
FROM activity AS a
JOIN cohort_sizes AS s ON s.cohort_month = a.cohort_month
ORDER BY a.cohort_month, a.months_since_signup;
