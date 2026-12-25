-- Current-period share of the three highest-revenue clients.
-- Eligible clients have positive current-period revenue.
WITH ranked AS (
    SELECT
        client_id,
        current_revenue_usd,
        ROW_NUMBER() OVER (
            ORDER BY current_revenue_usd DESC, client_id
        ) AS revenue_rank
    FROM clients
    WHERE current_revenue_usd > 0
)
SELECT
    COUNT(*) AS revenue_generating_clients,
    COALESCE(SUM(current_revenue_usd), 0) AS total_revenue_usd,
    COALESCE(SUM(CASE WHEN revenue_rank <= 3 THEN current_revenue_usd ELSE 0 END), 0)
        AS top_three_revenue_usd,
    ROUND(
        100.0 * SUM(CASE WHEN revenue_rank <= 3 THEN current_revenue_usd ELSE 0 END)
        / NULLIF(SUM(current_revenue_usd), 0), 2
    ) AS top_three_share_pct
FROM ranked;
