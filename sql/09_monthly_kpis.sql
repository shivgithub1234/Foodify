-- ---------------------------------------------------------------------------
-- Foodify — monthly KPI trend
--
-- One row per calendar month. Feeds the trend charts in the Excel workbook and
-- the "Growth" page of the Power BI dashboard.
-- ---------------------------------------------------------------------------

WITH session_months AS (
    SELECT
        session_month,
        COUNT(*)                 AS sessions,
        COUNT(DISTINCT user_id)  AS active_users,
        SUM(hit_cart)            AS cart_sessions,
        SUM(hit_checkout)        AS checkout_sessions,
        SUM(hit_order)           AS order_sessions
    FROM v_session_funnel
    GROUP BY session_month
),
order_months AS (
    SELECT
        order_month,
        COUNT(*)                AS orders,
        SUM(order_value)        AS revenue,
        AVG(order_value)        AS aov,
        COUNT(DISTINCT user_id) AS buyers
    FROM orders
    GROUP BY order_month
),
signup_months AS (
    SELECT signup_month, COUNT(*) AS new_users
    FROM users
    GROUP BY signup_month
)

SELECT
    s.session_month                                AS month,
    COALESCE(n.new_users, 0)                       AS new_users,
    s.active_users,
    s.sessions,
    COALESCE(o.orders, 0)                          AS orders,
    COALESCE(o.buyers, 0)                          AS buyers,
    ROUND(COALESCE(o.revenue, 0), 0)               AS revenue,
    ROUND(COALESCE(o.aov, 0), 2)                   AS aov,
    ROUND(100.0 * s.order_sessions / NULLIF(s.sessions, 0), 1)            AS conversion_pct,
    ROUND(100.0 * (s.cart_sessions - s.order_sessions)
          / NULLIF(s.cart_sessions, 0), 1)                                AS cart_abandon_pct,
    ROUND(100.0 * s.order_sessions / NULLIF(s.checkout_sessions, 0), 1)   AS checkout_completion_pct
FROM session_months AS s
LEFT JOIN order_months  AS o ON o.order_month   = s.session_month
LEFT JOIN signup_months AS n ON n.signup_month  = s.session_month
ORDER BY s.session_month;
