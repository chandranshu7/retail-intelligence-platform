-- Customer health. Of customers acquired in each quarter, what share bought again within 90 days
-- and within 12 months? Only customers who signed up inside the data window (genuinely new), and
-- only cohorts old enough to have a full follow-up window.
-- Techniques: CTEs, DATE_TRUNC cohorts, BOOL_OR, maturity-aware averages.
with params as (
    select max(date) as extract_date, min(date) as data_start from marts.dim_date
),

new_customers as (
    select c.customer_id, c.segment, c.first_purchase_date
    from marts.dim_customer as c
    cross join params as p
    where c.first_purchase_date is not null and c.signup_date >= p.data_start
),

repeat_flags as (
    select
        n.customer_id,
        n.segment,
        n.first_purchase_date,
        date_trunc('quarter', n.first_purchase_date)::date as cohort_quarter,
        bool_or(s.order_date > n.first_purchase_date and s.order_date <= n.first_purchase_date + 90) as repeat_90d,
        bool_or(s.order_date > n.first_purchase_date and s.order_date <= n.first_purchase_date + 365) as repeat_365d
    from new_customers as n
    join marts.fact_sales as s on n.customer_id = s.customer_id
    group by 1, 2, 3, 4
)

select
    to_char(cohort_quarter, 'YYYY-"Q"Q') as cohort,
    count(*) as new_customers,
    round(100 * avg(repeat_90d::int) filter (where first_purchase_date <= p.extract_date - 90), 1) as pct_repeat_90d,
    round(100 * avg(repeat_365d::int) filter (where first_purchase_date <= p.extract_date - 365), 1) as pct_repeat_12m
from repeat_flags
cross join params as p
group by cohort_quarter
order by cohort_quarter;

-- Same population, 12-month repeat rate by the segment assigned at acquisition.
-- Customer health. Of customers acquired in each quarter, what share bought again within 90 days
-- and within 12 months? Only customers who signed up inside the data window (genuinely new), and
-- only cohorts old enough to have a full follow-up window.
-- Techniques: CTEs, DATE_TRUNC cohorts, BOOL_OR, maturity-aware averages.
with params as (
    select max(date) as extract_date, min(date) as data_start from marts.dim_date
),

new_customers as (
    select c.customer_id, c.segment, c.first_purchase_date
    from marts.dim_customer as c
    cross join params as p
    where c.first_purchase_date is not null and c.signup_date >= p.data_start
),

repeat_flags as (
    select
        n.customer_id,
        n.segment,
        n.first_purchase_date,
        date_trunc('quarter', n.first_purchase_date)::date as cohort_quarter,
        bool_or(s.order_date > n.first_purchase_date and s.order_date <= n.first_purchase_date + 90) as repeat_90d,
        bool_or(s.order_date > n.first_purchase_date and s.order_date <= n.first_purchase_date + 365) as repeat_365d
    from new_customers as n
    join marts.fact_sales as s on n.customer_id = s.customer_id
    group by 1, 2, 3, 4
)

select
    segment as acquisition_segment,
    count(*) filter (where first_purchase_date <= p.extract_date - 365) as matured_customers,
    round(100 * avg(repeat_365d::int) filter (where first_purchase_date <= p.extract_date - 365), 1) as pct_repeat_12m
from repeat_flags
cross join params as p
group by segment
order by pct_repeat_12m desc;
