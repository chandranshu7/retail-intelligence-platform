-- Selling below cost is only acceptable when a discount was applied.
select sales_line_id, net_revenue, cogs, gross_margin
from {{ ref('fact_sales') }}
where gross_margin < 0 and not is_discounted
