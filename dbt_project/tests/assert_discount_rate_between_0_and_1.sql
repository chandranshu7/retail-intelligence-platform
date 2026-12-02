-- Discount can never be negative or exceed the gross sale (discount rate must be 0..100%).
select sales_line_id, gross_sales, discount_amount
from {{ ref('fact_sales') }}
where discount_amount < 0 or discount_amount > gross_sales
