select
    sales_line_id,
    order_id,
    to_char(order_date, 'YYYYMMDD')::int as order_date_key,
    order_date,
    sku,
    customer_id,
    store_id,
    campaign_id,
    quantity,
    unit_price,
    unit_cost,
    discount_amount,
    gross_sales,
    net_revenue,
    cogs,
    gross_margin,
    is_discounted
from {{ ref('int_sales_lines') }}
