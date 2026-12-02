select
    return_id,
    sales_line_id,
    to_char(return_date, 'YYYYMMDD')::int as return_date_key,
    return_date,
    sku,
    store_id,
    quantity_returned,
    refund_amount,
    return_reason
from {{ ref('stg_returns') }}
where dq_issue is null
