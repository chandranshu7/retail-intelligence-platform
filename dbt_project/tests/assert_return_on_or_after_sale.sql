-- A return cannot be dated before the sale it refunds.
select r.return_id, r.return_date, s.order_date
from {{ ref('fact_returns') }} as r
join {{ ref('fact_sales') }} as s on r.sales_line_id = s.sales_line_id
where r.return_date < s.order_date
