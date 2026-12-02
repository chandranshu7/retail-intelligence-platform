select
    c.customer_id,
    c.segment,
    c.city,
    c.province,
    c.signup_date,
    f.first_purchase_date
from {{ ref('stg_customers') }} as c
left join {{ ref('int_customer_first_purchase') }} as f on c.customer_id = f.customer_id

union all

-- Member row for guest checkouts and sales whose customer_id was missing
select 'GUEST', 'Guest', 'Unknown', null, null, null
