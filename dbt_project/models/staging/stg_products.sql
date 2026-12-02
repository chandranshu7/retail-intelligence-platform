select
    sku,
    product_name,
    initcap(trim(category)) as category,          -- fixes values like '  ring '
    coalesce(collection, 'Unknown') as collection,
    brand_name,
    brand_tier,
    unit_cost::numeric(12, 2) as unit_cost,
    msrp::numeric(12, 2) as msrp,
    lead_time_days::int as lead_time_days,
    launch_date::date as launch_date
from {{ source('raw', 'products') }}
