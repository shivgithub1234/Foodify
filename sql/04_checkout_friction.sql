-- ---------------------------------------------------------------------------
-- Foodify — checkout friction, cut by payment method and device
--
-- Drills into the worst leg found by 03_funnel_analysis.sql: of the sessions
-- that reached checkout_start, how many actually placed the order?
--
-- Cash-on-delivery sessions carry an extra confirmation step, so they are
-- expected to lag. That gap is the baseline for the "simplified checkout"
-- experiment (EXP-02) in docs/ab-tests.md.
-- ---------------------------------------------------------------------------

SELECT
    payment_method,
    device,
    COUNT(*)                                               AS checkout_sessions,
    SUM(hit_order)                                         AS completed_orders,
    ROUND(100.0 * SUM(hit_order) / NULLIF(COUNT(*), 0), 1) AS checkout_completion_pct,
    ROUND(100.0 * (COUNT(*) - SUM(hit_order)) / NULLIF(COUNT(*), 0), 1) AS abandon_pct,
    ROUND(SUM(order_value), 2)                             AS revenue
FROM v_session_funnel
WHERE hit_checkout = 1
GROUP BY payment_method, device
ORDER BY checkout_completion_pct ASC;
