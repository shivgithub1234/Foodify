-- ---------------------------------------------------------------------------
-- Foodify — RFM segmentation, one row per user
--
-- Reads v_user_rfm (defined in 02_views.sql), which computes:
--   recency_days / frequency / monetary  -> NTILE(5) quintile scores
--   sessions                             -> engagement quintile
--   and the rule-based persona assignment
--
-- Output feeds powerbi/exports/dim_user_persona.csv and the RFM sheet of the
-- Excel workbook.
-- ---------------------------------------------------------------------------

SELECT
    user_id,
    persona,
    latent_persona,
    signup_month,
    city,
    dietary_preference,
    acquisition_channel,
    device,
    sessions,
    menu_views,
    carts,
    checkouts,
    active_days,
    frequency,
    monetary,
    avg_basket,
    avg_discount_pct,
    restaurants_tried,
    recency_days,
    r_score,
    f_score,
    m_score,
    engagement_score,
    rfm_total,
    orders_per_session
FROM v_user_rfm
ORDER BY persona, rfm_total DESC, user_id;
