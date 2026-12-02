-- No fact row may be dated after the source extract date.
select 'fact_sales' as model, sales_line_id as id, order_date as dt
from {{ ref('fact_sales') }} where order_date > '{{ var("extract_date") }}'::date
union all
select 'fact_returns', return_id, return_date
from {{ ref('fact_returns') }} where return_date > '{{ var("extract_date") }}'::date
union all
select 'fact_inventory_snapshot', sku || '@' || store_id, snapshot_date
from {{ ref('fact_inventory_snapshot') }} where snapshot_date > '{{ var("extract_date") }}'::date
