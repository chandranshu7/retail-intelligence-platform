-- net_revenue must equal quantity × unit_price − discount_amount (1 cent tolerance),
-- and gross_margin must equal net_revenue − quantity × unit_cost.
select sales_line_id, quantity, unit_price, discount_amount, net_revenue, gross_margin
from {{ ref('fact_sales') }}
where abs(net_revenue - (quantity * unit_price - discount_amount)) > 0.01
   or abs(gross_margin - (net_revenue - quantity * unit_cost)) > 0.01
