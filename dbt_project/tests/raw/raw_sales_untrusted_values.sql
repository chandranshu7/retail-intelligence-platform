{{ config(severity='warn') }}
-- Expected to fire: raw sales values staging must quarantine.
-- CASE guards the casts: Postgres does not guarantee short-circuit evaluation of OR.
with checked as (
    select
        sales_line_id,
        case
            when not pg_input_is_valid(order_date, 'date') then 'invalid_date'
            when order_date::date > '{{ var("extract_date") }}'::date then 'future_date'
            when quantity::int <= 0 then 'negative_quantity'
            when discount_amount::numeric > quantity::int * unit_price::numeric then 'discount_exceeds_gross'
        end as issue
    from {{ source('raw', 'sales') }}
)

select * from checked where issue is not null
