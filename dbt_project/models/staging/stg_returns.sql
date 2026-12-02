-- Return lines, typed, validated against the sale they refer to.
with returns as (
    select distinct * from {{ source('raw', 'returns') }}
),

sales as (
    select sales_line_id, order_date, quantity, dq_issue from {{ ref('stg_sales') }}
)

select
    r.return_id,
    r.sales_line_id,
    r.return_date::date as return_date,
    r.sku,
    r.store_id,
    r.quantity_returned::int as quantity_returned,
    r.refund_amount::numeric(12, 2) as refund_amount,
    r.return_reason,
    case
        when s.sales_line_id is null then 'sale_not_found'
        when s.dq_issue is not null then 'sale_rejected'
        when r.return_date::date < s.order_date then 'return_before_sale'
        when r.return_date::date > '{{ var("extract_date") }}'::date then 'future_date'
        when r.quantity_returned::int > s.quantity then 'return_exceeds_sold'
    end as dq_issue
from returns as r
left join sales as s on r.sales_line_id = s.sales_line_id
