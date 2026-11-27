-- ---------------------------------------------------------------------------
-- Foodify — analytical views
--
-- Applied by python/load_sqlite.py right after 01_schema.sql, so every
-- analysis script can lean on the same definitions instead of re-deriving
-- session flags and RFM scores.
--
--   v_session_funnel  one row per session, one flag per funnel step
--   v_user_rfm        one row per user: RFM quintiles, engagement and the
--                     derived behavioural persona
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS v_session_funnel;
DROP VIEW IF EXISTS v_user_rfm;

CREATE VIEW v_session_funnel AS
SELECT
    e.session_id,
    MIN(e.user_id)        AS user_id,
    MIN(e.event_date)     AS session_date,
    SUBSTR(MIN(e.event_date), 1, 7) AS session_month,
    MAX(e.payment_method) AS payment_method,
    MAX(e.device)         AS device,
    MAX(e.restaurant_id)  AS restaurant_id,
    MAX(CASE WHEN e.event_type = 'session_start'  THEN 1 ELSE 0 END) AS hit_session,
    MAX(CASE WHEN e.event_type = 'menu_view'      THEN 1 ELSE 0 END) AS hit_menu,
    MAX(CASE WHEN e.event_type = 'add_to_cart'    THEN 1 ELSE 0 END) AS hit_cart,
    MAX(CASE WHEN e.event_type = 'checkout_start' THEN 1 ELSE 0 END) AS hit_checkout,
    MAX(CASE WHEN e.event_type = 'order_placed'   THEN 1 ELSE 0 END) AS hit_order,
    MAX(CASE WHEN e.event_type = 'order_placed' THEN e.event_value ELSE 0 END) AS order_value
FROM events AS e
GROUP BY e.session_id;


-- RFM + engagement + persona, one row per registered user ---------------------
--
-- Persona rules, evaluated in priority order (every user lands in exactly one):
--   Window Shopper          browses a lot, (almost) never converts
--   Lapsed Diner            has ordered, but has gone quiet  -> churn risk
--   Loyal Foodie            frequent, high value, highly engaged
--   Weekend Family Feaster  infrequent, but large premium baskets
--   Health-First Eater      plant-forward diet, steady mid-value orders
--   Budget Bite-Sizer       frequent but small, discount-led baskets
--
-- `latent_persona` is the simulation's ground truth. It is carried through so
-- the rules can be scored against it (see sql/07_persona_profile.sql) and is
-- never an input to the rules themselves.
CREATE VIEW v_user_rfm AS
WITH bounds AS (
    SELECT MAX(event_date) AS as_of_date FROM events
),

engagement AS (
    SELECT
        e.user_id,
        COUNT(DISTINCT e.session_id)                                    AS sessions,
        SUM(CASE WHEN e.event_type = 'menu_view'      THEN 1 ELSE 0 END) AS menu_views,
        SUM(CASE WHEN e.event_type = 'add_to_cart'    THEN 1 ELSE 0 END) AS carts,
        SUM(CASE WHEN e.event_type = 'checkout_start' THEN 1 ELSE 0 END) AS checkouts,
        COUNT(DISTINCT e.event_date)                                    AS active_days
    FROM events AS e
    GROUP BY e.user_id
),

purchases AS (
    SELECT
        o.user_id,
        COUNT(*)                        AS frequency,
        SUM(o.order_value)              AS monetary,
        AVG(o.order_value)              AS avg_basket,
        AVG(o.discount_pct)             AS avg_discount_pct,
        MAX(o.order_date)               AS last_order_date,
        COUNT(DISTINCT o.restaurant_id) AS restaurants_tried
    FROM orders AS o
    GROUP BY o.user_id
),

user_facts AS (
    SELECT
        u.user_id,
        u.signup_month,
        u.city,
        u.age_band,
        u.dietary_preference,
        u.acquisition_channel,
        u.device,
        u.latent_persona,
        COALESCE(e.sessions, 0)                    AS sessions,
        COALESCE(e.menu_views, 0)                  AS menu_views,
        COALESCE(e.carts, 0)                       AS carts,
        COALESCE(e.checkouts, 0)                   AS checkouts,
        COALESCE(e.active_days, 0)                 AS active_days,
        COALESCE(p.frequency, 0)                   AS frequency,
        ROUND(COALESCE(p.monetary, 0), 2)          AS monetary,
        ROUND(COALESCE(p.avg_basket, 0), 2)        AS avg_basket,
        ROUND(COALESCE(p.avg_discount_pct, 0), 1)  AS avg_discount_pct,
        COALESCE(p.restaurants_tried, 0)           AS restaurants_tried,
        p.last_order_date,
        -- Days between the user's last order and the latest event in the data.
        CAST(JULIANDAY((SELECT as_of_date FROM bounds))
             - JULIANDAY(p.last_order_date) AS INTEGER) AS recency_days
    FROM users AS u
    LEFT JOIN engagement AS e ON e.user_id = u.user_id
    LEFT JOIN purchases  AS p ON p.user_id = u.user_id
),

scored AS (
    SELECT
        f.*,
        -- Quintiles are computed over purchasers only; non-purchasers score 0.
        -- Recency is scored DESC so that "fewer days ago" earns a 5.
        CASE WHEN f.frequency = 0 THEN 0 ELSE
            NTILE(5) OVER (PARTITION BY MIN(f.frequency, 1) ORDER BY f.recency_days DESC)
        END AS r_score,
        CASE WHEN f.frequency = 0 THEN 0 ELSE
            NTILE(5) OVER (PARTITION BY MIN(f.frequency, 1) ORDER BY f.frequency ASC)
        END AS f_score,
        CASE WHEN f.frequency = 0 THEN 0 ELSE
            NTILE(5) OVER (PARTITION BY MIN(f.frequency, 1) ORDER BY f.monetary ASC)
        END AS m_score,
        NTILE(5) OVER (ORDER BY f.sessions ASC) AS engagement_score
    FROM user_facts AS f
)

SELECT
    s.*,
    ROUND(1.0 * s.frequency / NULLIF(s.sessions, 0), 3) AS orders_per_session,
    s.r_score + s.f_score + s.m_score                   AS rfm_total,
    CASE
        -- Engagement without conversion: the funnel-friction cohort.
        WHEN s.sessions >= 4
             AND (s.frequency = 0 OR 1.0 * s.frequency / s.sessions < 0.12)
            THEN 'Window Shopper'
        -- Has bought, but has gone quiet for a full quarter: churn risk.
        WHEN s.frequency > 0 AND s.recency_days >= 75
            THEN 'Lapsed Diner'
        -- Frequent AND highly engaged, whatever the basket size.
        WHEN s.f_score >= 4 AND s.engagement_score >= 4
            THEN 'Loyal Foodie'
        -- Affordability-led: a premium basket defines this persona.
        WHEN s.avg_basket >= 700
            THEN 'Weekend Family Feaster'
        -- Diet-led: plant-forward preference with a mid-value basket.
        WHEN s.dietary_preference IN ('vegan', 'jain', 'vegetarian')
             AND s.frequency >= 1 AND s.avg_basket >= 280
            THEN 'Health-First Eater'
        -- Everything left over: frequent-but-small, discount-led baskets.
        ELSE 'Budget Bite-Sizer'
    END AS persona
FROM scored AS s;
