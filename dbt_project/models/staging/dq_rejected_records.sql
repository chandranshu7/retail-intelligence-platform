-- Audit trail: every record quarantined by staging, with the reason. Not loaded into marts.
select 'sales' as table_name, sales_line_id as record_id, dq_issue as issue, order_date_raw as raw_date
from {{ ref('stg_sales') }}
where dq_issue is not null

union all

select 'returns', return_id, dq_issue, return_date::text
from {{ ref('stg_returns') }}
where dq_issue is not null
