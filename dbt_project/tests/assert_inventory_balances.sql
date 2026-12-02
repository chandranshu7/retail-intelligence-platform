-- Week over week: closing = previous closing + received + returned − sold; stock never negative.
with ordered as (
    select
        *,
        lag(units_on_hand) over (partition by sku, store_id order by snapshot_date) as prev_on_hand
    from {{ ref('fact_inventory_snapshot') }}
)

select sku, store_id, snapshot_date, prev_on_hand, units_received, units_returned, units_sold, units_on_hand
from ordered
where units_on_hand < 0
   or (prev_on_hand is not null
       and units_on_hand <> prev_on_hand + units_received + units_returned - units_sold)
