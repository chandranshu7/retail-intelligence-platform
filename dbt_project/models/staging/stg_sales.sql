-- All sales lines, typed. Exact duplicates are dropped; null customer_id becomes GUEST.
-- Rows that cannot be trusted keep a dq_issue label and are excluded downstream.
with deduped as (
    select distinct * from {{ source('raw', 'sales') }}
),

typed as (
    select
        sales_line_id,
        order_id,
        case when pg_input_is_valid(order_date, 'date') then order_date::date end as order_date,
        order_date as order_date_raw,
        sku,
        coalesce(customer_id, 'GUEST') as customer_id,
        customer_id is null as is_customer_id_imputed,
        store_id,
        campaign_id,
        quantity::int as quantity,
        unit_price::numeric(12, 2) as unit_price,
        unit_cost::numeric(12, 2) as unit_cost,
        discount_amount::numeric(12, 2) as discount_amount
    from deduped
)

select
    *,
    case
        when order_date is null then 'invalid_date'
        when order_date > '{{ var("extract_date") }}'::date then 'future_date'
        when quantity <= 0 then 'negative_quantity'
        when discount_amount < 0 or discount_amount > quantity * unit_price then 'discount_exceeds_gross'
    end as dq_issue
from typed
