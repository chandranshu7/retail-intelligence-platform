select
    to_char(snapshot_date, 'YYYYMMDD')::int as snapshot_date_key,
    snapshot_date,
    sku,
    store_id,
    units_on_hand,
    units_received,
    units_returned,
    units_sold,
    units_on_hand = 0 as is_stockout
from {{ ref('stg_inventory_snapshots') }}
