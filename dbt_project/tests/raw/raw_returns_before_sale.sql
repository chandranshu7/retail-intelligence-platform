{{ config(severity='warn') }}
-- Expected to fire: raw returns dated before their (validly dated) sale.
select r.return_id, r.return_date, s.order_date
from {{ source('raw', 'returns') }} as r
join {{ source('raw', 'sales') }} as s on r.sales_line_id = s.sales_line_id
where case when pg_input_is_valid(s.order_date, 'date') then r.return_date::date < s.order_date::date end
