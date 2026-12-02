with bounds as (
    select min(order_date) as first_day from {{ ref('int_sales_lines') }}
),

days as (
    select generate_series(first_day, '{{ var("extract_date") }}'::date, interval '1 day')::date as date_day
    from bounds
)

select
    to_char(d.date_day, 'YYYYMMDD')::int as date_key,
    d.date_day as date,
    extract(year from d.date_day)::int as year,
    extract(year from d.date_day + interval '1 month')::int as fiscal_year,  -- Dec–Nov; FY2026 = Dec 2025–Nov 2026
    extract(quarter from d.date_day)::int as quarter,
    extract(month from d.date_day)::int as month,
    to_char(d.date_day, 'FMMonth') as month_name,
    date_trunc('month', d.date_day)::date as month_start_date,
    extract(week from d.date_day)::int as iso_week,
    extract(isodow from d.date_day)::int as day_of_week,
    extract(isodow from d.date_day) in (6, 7) as is_weekend,
    h.holiday_name
from days as d
left join {{ ref('stg_holidays') }} as h on d.date_day = h.holiday_date
