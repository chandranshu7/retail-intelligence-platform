-- distinct drops exact duplicate rows; uniqueness of customer_id is tested afterwards
with deduped as (
    select distinct * from {{ source('raw', 'customers') }}
)

select
    customer_id,
    segment,
    coalesce(city, 'Unknown') as city,
    province,
    signup_date::date as signup_date
from deduped
