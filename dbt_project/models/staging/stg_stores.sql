select
    store_id,
    store_name,
    channel,
    city,
    province,
    opened_date::date as opened_date
from {{ source('raw', 'stores') }}
