-- ---------------------------------------------------------------------------
-- Foodify — funnel analysis
--
-- Question: where does a session leak between browsing and a placed order?
--
-- Grain: one row per funnel step. Reported per step:
--   sessions           sessions that reached the step
--   step_conv_pct      conversion from the PREVIOUS step (step-to-step)
--   overall_conv_pct   conversion from session_start     (cumulative)
--   drop_off_pct       share of the previous step lost here
--
-- What it surfaces: discovery is healthy, but the
-- add_to_cart -> checkout_start -> order_placed legs bleed badly. That is
-- checkout friction, and it is the evidence behind experiment EXP-02.
-- ---------------------------------------------------------------------------

WITH funnel AS (
    SELECT 1 AS step_no, 'session_start'  AS funnel_step, SUM(hit_session)  AS sessions FROM v_session_funnel
    UNION ALL
    SELECT 2, 'menu_view',      SUM(hit_menu)     FROM v_session_funnel
    UNION ALL
    SELECT 3, 'add_to_cart',    SUM(hit_cart)     FROM v_session_funnel
    UNION ALL
    SELECT 4, 'checkout_start', SUM(hit_checkout) FROM v_session_funnel
    UNION ALL
    SELECT 5, 'order_placed',   SUM(hit_order)    FROM v_session_funnel
),

with_previous AS (
    SELECT
        step_no,
        funnel_step,
        sessions,
        LAG(sessions)         OVER (ORDER BY step_no) AS prev_sessions,
        FIRST_VALUE(sessions) OVER (ORDER BY step_no) AS top_sessions
    FROM funnel
)

SELECT
    step_no,
    funnel_step,
    sessions,
    ROUND(100.0 * sessions / NULLIF(prev_sessions, 0), 1) AS step_conv_pct,
    ROUND(100.0 * sessions / NULLIF(top_sessions, 0), 1)  AS overall_conv_pct,
    COALESCE(prev_sessions - sessions, 0)                 AS sessions_lost,
    ROUND(100.0 * (prev_sessions - sessions) / NULLIF(prev_sessions, 0), 1) AS drop_off_pct
FROM with_previous
ORDER BY step_no;
