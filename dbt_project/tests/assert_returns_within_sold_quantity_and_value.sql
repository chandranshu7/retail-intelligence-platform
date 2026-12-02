-- Units returned and money refunded per sales line cannot exceed what was sold.
select s.sales_line_id, s.quantity, s.net_revenue,
       sum(r.quantity_returned) as qty_returned, sum(r.refund_amount) as refunded
from {{ ref('fact_returns') }} as r
join {{ ref('fact_sales') }} as s on r.sales_line_id = s.sales_line_id
group by s.sales_line_id, s.quantity, s.net_revenue
having sum(r.quantity_returned) > s.quantity or sum(r.refund_amount) > s.net_revenue + 0.01
