select
    snapshot_date::date as snapshot_date,
    sku,
    store_id,
    units_on_hand::int as units_on_hand,
    units_received::int as units_received,
    units_returned::int as units_returned,
    units_sold::int as units_sold
from {{ source('raw', 'inventory_snapshots') }}
