-- Trusted sales lines with line-level business metrics (definitions in docs/data_model.md).
select
    sales_line_id,
    order_id,
    order_date,
    sku,
    customer_id,
    store_id,
    campaign_id,
    quantity,
    unit_price,
    unit_cost,
    discount_amount,
    quantity * unit_price as gross_sales,
    quantity * unit_price - discount_amount as net_revenue,
    quantity * unit_cost as cogs,
    quantity * unit_price - discount_amount - quantity * unit_cost as gross_margin,
    discount_amount > 0 as is_discounted
from {{ ref('stg_sales') }}
where dq_issue is null
