-- One row per observed client; USD values are whole dollars in this sample.
-- Classifications describe revenue patterns, not verified relationship status.
WITH classified AS (
    SELECT
        client_id,
        segment,
        prior_revenue_usd AS prior,
        current_revenue_usd AS current,
        current_revenue_usd - prior_revenue_usd AS delta,
        CASE
            WHEN prior_revenue_usd = 0 AND current_revenue_usd > 0
                THEN 'new_revenue'
            WHEN prior_revenue_usd > 0 AND current_revenue_usd = 0
                THEN 'no_current_revenue'
            WHEN current_revenue_usd > prior_revenue_usd
                THEN 'expansion'
            WHEN current_revenue_usd < prior_revenue_usd
                THEN 'contraction'
            ELSE 'unchanged'
        END AS driver
    FROM clients
),
bridge AS (
    SELECT
        'All clients' AS segment,
        SUM(prior) AS prior_revenue_usd,
        SUM(current) AS current_revenue_usd,
        SUM(CASE WHEN driver = 'new_revenue' THEN delta ELSE 0 END) AS new_revenue_usd,
        SUM(CASE WHEN driver = 'expansion' THEN delta ELSE 0 END) AS expansion_usd,
        SUM(CASE WHEN driver = 'contraction' THEN delta ELSE 0 END) AS contraction_usd,
        SUM(CASE WHEN driver = 'no_current_revenue' THEN delta ELSE 0 END) AS no_current_revenue_usd,
        SUM(delta) AS net_change_usd
    FROM classified
    UNION ALL
    SELECT
        segment,
        SUM(prior),
        SUM(current),
        SUM(CASE WHEN driver = 'new_revenue' THEN delta ELSE 0 END),
        SUM(CASE WHEN driver = 'expansion' THEN delta ELSE 0 END),
        SUM(CASE WHEN driver = 'contraction' THEN delta ELSE 0 END),
        SUM(CASE WHEN driver = 'no_current_revenue' THEN delta ELSE 0 END),
        SUM(delta)
    FROM classified
    GROUP BY segment
)
SELECT *, ROUND(100.0 * net_change_usd / NULLIF(prior_revenue_usd, 0), 2) AS growth_pct
FROM bridge
ORDER BY CASE WHEN segment = 'All clients' THEN 0 ELSE 1 END, segment;
