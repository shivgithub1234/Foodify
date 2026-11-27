-- ---------------------------------------------------------------------------
-- Foodify — persona profile table (the deck-ready summary)
--
-- One row per behavioural persona with the numbers that define it: size,
-- engagement, purchase frequency, affordability, dietary skew, churn risk and
-- revenue share. `rule_match_pct` scores the derived rules against the
-- simulation's ground-truth persona, as a sanity check on the segmentation.
-- ---------------------------------------------------------------------------

WITH totals AS (
    SELECT
        COUNT(*)      AS all_users,
        SUM(monetary) AS all_revenue
    FROM v_user_rfm
)

SELECT
    r.persona,
    COUNT(*)                                                      AS users,
    ROUND(100.0 * COUNT(*) / (SELECT all_users FROM totals), 1)   AS user_share_pct,
    ROUND(AVG(r.sessions), 1)                                     AS avg_sessions,
    ROUND(AVG(r.frequency), 2)                                    AS avg_orders,
    ROUND(AVG(r.avg_basket), 0)                                   AS avg_basket,
    ROUND(AVG(r.avg_discount_pct), 1)                             AS avg_discount_pct,
    ROUND(AVG(r.recency_days), 0)                                 AS avg_recency_days,
    ROUND(AVG(r.orders_per_session), 3)                           AS orders_per_session,
    ROUND(100.0 * SUM(CASE WHEN r.dietary_preference IN ('vegan', 'jain', 'vegetarian')
                           THEN 1 ELSE 0 END) / COUNT(*), 1)      AS plant_forward_pct,
    ROUND(100.0 * SUM(CASE WHEN r.frequency >= 2 THEN 1 ELSE 0 END) / COUNT(*), 1)
                                                                  AS repeat_order_pct,
    ROUND(SUM(r.monetary), 0)                                     AS revenue,
    ROUND(100.0 * SUM(r.monetary) / (SELECT all_revenue FROM totals), 1)
                                                                  AS revenue_share_pct,
    ROUND(100.0 * SUM(CASE WHEN r.persona = r.latent_persona THEN 1 ELSE 0 END)
          / COUNT(*), 1)                                          AS rule_match_pct
FROM v_user_rfm AS r
GROUP BY r.persona
ORDER BY revenue DESC;
