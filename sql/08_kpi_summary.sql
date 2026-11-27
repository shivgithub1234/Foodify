-- ---------------------------------------------------------------------------
-- Foodify — headline KPI scorecard
--
-- One row per KPI (metric_group / metric / value / unit) so the same result
-- set can drive the Excel KPI sheet and a Power BI card visual without
-- reshaping. Baselines for the A/B tests in docs/ab-tests.md are read off
-- `Conversion` and `Retention` below.
-- ---------------------------------------------------------------------------

WITH ev AS (
    SELECT
        COUNT(*)                        AS events,
        COUNT(DISTINCT session_id)      AS sessions,
        COUNT(DISTINCT user_id)         AS active_users,
        COUNT(DISTINCT event_date)      AS active_days
    FROM events
),
fn AS (
    SELECT
        SUM(hit_menu)     AS menu_sessions,
        SUM(hit_cart)     AS cart_sessions,
        SUM(hit_checkout) AS checkout_sessions,
        SUM(hit_order)    AS order_sessions
    FROM v_session_funnel
),
od AS (
    SELECT
        COUNT(*)                 AS orders,
        SUM(order_value)         AS revenue,
        AVG(order_value)         AS aov,
        AVG(item_count)          AS avg_items,
        AVG(discount_pct)        AS avg_discount,
        AVG(delivery_minutes)    AS avg_delivery
    FROM orders
),
us AS (
    SELECT
        COUNT(*)                                                     AS registered_users,
        SUM(CASE WHEN frequency >= 1 THEN 1 ELSE 0 END)              AS buyers,
        SUM(CASE WHEN frequency >= 2 THEN 1 ELSE 0 END)              AS repeat_buyers,
        SUM(CASE WHEN frequency > 0 AND recency_days >= 60 THEN 1 ELSE 0 END) AS lapsed_buyers,
        SUM(CASE WHEN persona = 'Window Shopper' THEN 1 ELSE 0 END)  AS window_shoppers
    FROM v_user_rfm
)

SELECT 'Volume'     AS metric_group, 'Total events'                  AS metric, CAST(events AS REAL)            AS value, 'count' AS unit FROM ev
UNION ALL SELECT 'Volume',     'Total sessions',                    CAST(sessions AS REAL),         'count'   FROM ev
UNION ALL SELECT 'Volume',     'Active users',                      CAST(active_users AS REAL),     'count'   FROM ev
UNION ALL SELECT 'Volume',     'Registered users',                  CAST(registered_users AS REAL), 'count'   FROM us
UNION ALL SELECT 'Volume',     'Total orders',                      CAST(orders AS REAL),           'count'   FROM od
UNION ALL SELECT 'Revenue',    'Net revenue',                       ROUND(revenue, 0),              'currency' FROM od
UNION ALL SELECT 'Revenue',    'Average order value (AOV)',         ROUND(aov, 2),                  'currency' FROM od
UNION ALL SELECT 'Revenue',    'Average items per order',           ROUND(avg_items, 2),            'count'   FROM od
UNION ALL SELECT 'Revenue',    'Average discount',                  ROUND(avg_discount, 1),         'pct'     FROM od
UNION ALL SELECT 'Revenue',    'Revenue per active user (ARPU)',    ROUND((SELECT revenue FROM od) / (SELECT active_users FROM ev), 2), 'currency' FROM ev
UNION ALL SELECT 'Conversion', 'Session to order conversion',       ROUND(100.0 * (SELECT order_sessions FROM fn) / (SELECT sessions FROM ev), 1), 'pct' FROM ev
UNION ALL SELECT 'Conversion', 'Menu view to cart',                 ROUND(100.0 * cart_sessions / NULLIF(menu_sessions, 0), 1),     'pct' FROM fn
UNION ALL SELECT 'Conversion', 'Cart to checkout',                  ROUND(100.0 * checkout_sessions / NULLIF(cart_sessions, 0), 1), 'pct' FROM fn
UNION ALL SELECT 'Conversion', 'Checkout to order',                 ROUND(100.0 * order_sessions / NULLIF(checkout_sessions, 0), 1),'pct' FROM fn
UNION ALL SELECT 'Conversion', 'Cart abandonment',                  ROUND(100.0 * (cart_sessions - order_sessions) / NULLIF(cart_sessions, 0), 1), 'pct' FROM fn
UNION ALL SELECT 'Retention',  'Buyer activation (ordered at least once)', ROUND(100.0 * buyers / NULLIF(registered_users, 0), 1), 'pct' FROM us
UNION ALL SELECT 'Retention',  'Repeat order rate (2+ orders)',     ROUND(100.0 * repeat_buyers / NULLIF(buyers, 0), 1),   'pct' FROM us
UNION ALL SELECT 'Retention',  'Lapsed buyers (60+ days quiet)',    ROUND(100.0 * lapsed_buyers / NULLIF(buyers, 0), 1),   'pct' FROM us
UNION ALL SELECT 'Retention',  'Window shoppers (never convert)',   ROUND(100.0 * window_shoppers / NULLIF(registered_users, 0), 1), 'pct' FROM us
UNION ALL SELECT 'Operations', 'Average delivery time',             ROUND(avg_delivery, 1),         'minutes' FROM od;
