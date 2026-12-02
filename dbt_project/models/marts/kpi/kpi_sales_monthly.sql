-- Revenue and margin by month × SKU (roll up to brand / category / month in BI).
-- Returns are counted in the month they happen. Returned units are restocked, so their cost is
-- added back: gross_margin_after_returns = gross_margin − refund_amount + cogs_returned.
with sales as (
    select
        date_trunc('month', order_date)::date as month_start,
        sku,
        sum(quantity) as units_sold,
        count(distinct order_id) as orders,
        sum(gross_sales) as gross_sales,
        sum(discount_amount) as discount_amount,
        sum(net_revenue) as net_revenue,
        sum(cogs) as cogs,
        sum(gross_margin) as gross_margin
    from {{ ref('fact_sales') }}
    group by 1, 2
),

returns as (
    select
        date_trunc('month', r.return_date)::date as month_start,
        r.sku,
        sum(r.quantity_returned) as units_returned,
        sum(r.refund_amount) as refund_amount,
        sum(r.quantity_returned * s.unit_cost) as cogs_returned
    from {{ ref('fact_returns') }} as r
    join {{ ref('fact_sales') }} as s on r.sales_line_id = s.sales_line_id
    group by 1, 2
)

select
    month_start,
    sku,
    p.brand_name,
    p.brand_tier,
    p.category,
    p.collection,
    coalesce(s.units_sold, 0) as units_sold,
    coalesce(s.orders, 0) as orders,
    coalesce(s.gross_sales, 0) as gross_sales,
    coalesce(s.discount_amount, 0) as discount_amount,
    coalesce(s.net_revenue, 0) as net_revenue,
    coalesce(s.cogs, 0) as cogs,
    coalesce(s.gross_margin, 0) as gross_margin,
    coalesce(r.units_returned, 0) as units_returned,
    coalesce(r.refund_amount, 0) as refund_amount,
    coalesce(s.net_revenue, 0) - coalesce(r.refund_amount, 0) as net_revenue_after_returns,
    coalesce(s.gross_margin, 0) - coalesce(r.refund_amount, 0) + coalesce(r.cogs_returned, 0)
        as gross_margin_after_returns,
    s.gross_margin / nullif(s.net_revenue, 0) as gross_margin_pct,
    s.discount_amount / nullif(s.gross_sales, 0) as discount_rate
from sales as s
full join returns as r using (month_start, sku)
join {{ ref('dim_product') }} as p using (sku)
