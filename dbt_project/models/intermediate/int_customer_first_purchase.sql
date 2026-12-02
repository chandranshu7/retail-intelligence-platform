select
    customer_id,
    min(order_date) as first_purchase_date
from {{ ref('int_sales_lines') }}
where customer_id <> 'GUEST'
group by customer_id
