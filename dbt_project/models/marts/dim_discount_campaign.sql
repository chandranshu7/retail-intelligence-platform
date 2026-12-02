select campaign_id, campaign_name, campaign_type, discount_pct, start_date, end_date
from {{ ref('stg_campaigns') }}
