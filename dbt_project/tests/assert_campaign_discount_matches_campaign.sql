-- Fixed-percentage campaigns: the line must fall inside the campaign dates and the discount
-- must equal gross_sales × discount_pct (1 cent tolerance). Full-price lines have no discount.
select f.sales_line_id, f.campaign_id, f.order_date, f.gross_sales, f.discount_amount, c.discount_pct
from {{ ref('fact_sales') }} as f
join {{ ref('dim_discount_campaign') }} as c on f.campaign_id = c.campaign_id
where (c.campaign_id = 'NONE' and f.discount_amount <> 0)
   or (c.start_date is not null and (
          f.order_date not between c.start_date and c.end_date
          or abs(f.discount_amount - round(f.gross_sales * c.discount_pct, 2)) > 0.01))
