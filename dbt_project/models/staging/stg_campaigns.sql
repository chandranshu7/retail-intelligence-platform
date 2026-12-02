select
    campaign_id,
    campaign_name,
    campaign_type,
    discount_pct::numeric(5, 4) as discount_pct,   -- null for CLIENTELING (varies per line)
    start_date::date as start_date,
    end_date::date as end_date
from {{ source('raw', 'campaigns') }}
