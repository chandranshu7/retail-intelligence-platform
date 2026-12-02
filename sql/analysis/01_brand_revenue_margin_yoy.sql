-- Q1. Which brands generate the most revenue and profit, and how fast is each growing?
-- Fiscal year = December–November (FY2026 = Dec 2025–Nov 2026), so every year holds exactly one
-- holiday season. Techniques: CTE, window functions (LAG for YoY, SUM OVER for share).
with by_year as (
    select
        p.brand_name,
        p.brand_tier,
        extract(year from f.order_date + interval '1 month')::int as fiscal_year,
        sum(f.net_revenue) as net_revenue,
        sum(f.gross_margin) as gross_margin
    from marts.fact_sales as f
    join marts.dim_product as p on f.sku = p.sku
    group by 1, 2, 3
)

select
    fiscal_year,
    brand_name,
    brand_tier,
    round(net_revenue) as net_revenue,
    round(gross_margin) as gross_margin,
    round(100 * gross_margin / net_revenue, 1) as gross_margin_pct,
    round(100 * net_revenue / sum(net_revenue) over (partition by fiscal_year), 1) as revenue_share_pct,
    round(100 * gross_margin / sum(gross_margin) over (partition by fiscal_year), 1) as margin_share_pct,
    round(100 * (net_revenue / lag(net_revenue) over (partition by brand_name order by fiscal_year) - 1), 1)
        as revenue_yoy_pct
from by_year
order by fiscal_year desc, gross_margin desc;
