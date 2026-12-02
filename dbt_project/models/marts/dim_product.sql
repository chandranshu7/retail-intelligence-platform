select
    sku,
    product_name,
    category,
    collection,
    brand_name,
    brand_tier,
    unit_cost,
    msrp,
    lead_time_days,
    launch_date
from {{ ref('stg_products') }}
