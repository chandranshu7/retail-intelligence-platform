select store_id, store_name, channel, city, province, opened_date
from {{ ref('stg_stores') }}
