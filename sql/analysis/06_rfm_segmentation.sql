-- Customer value. RFM (recency, frequency, monetary) quintiles over the full history, mapped to
-- action segments, compared with the segment assigned at acquisition. Guests excluded.
-- Ties: NTILE splits tied values by customer_id, so equal-frequency customers may land in
-- adjacent quintiles. Techniques: NTILE window functions, CASE segmentation, FILTER pivot.
with customer_stats as (
    select
        customer_id,
        max(order_date) as last_order_date,
        count(distinct order_id) as orders,
        sum(net_revenue) as net_revenue
    from marts.fact_sales
    where customer_id <> 'GUEST'
    group by customer_id
),

scored as (
    select
        *,
        ntile(5) over (order by last_order_date, customer_id) as r,
        ntile(5) over (order by orders, customer_id) as f,
        ntile(5) over (order by net_revenue, customer_id) as m
    from customer_stats
),

segmented as (
    select
        s.*,
        c.segment as acquisition_segment,
        case
            when r >= 4 and f >= 4 and m >= 4 then '1 Champions'
            when r >= 3 and f >= 3 then '2 Loyal'
            when r >= 4 and f <= 2 then '3 New / promising'
            when r <= 2 and f >= 3 then '4 At risk'
            when r <= 2 and f <= 2 then '6 Lapsed'
            else '5 Needs attention'
        end as rfm_segment
    from scored as s
    join marts.dim_customer as c on s.customer_id = c.customer_id
)

select
    rfm_segment,
    count(*) as customers,
    round(100.0 * count(*) / sum(count(*)) over (), 1) as pct_customers,
    round(sum(net_revenue)) as net_revenue,
    round(100 * sum(net_revenue) / sum(sum(net_revenue)) over (), 1) as pct_revenue,
    round(avg(orders), 1) as avg_orders,
    round(avg((select max(date) from marts.dim_date) - last_order_date)) as avg_days_since_last_order,
    count(*) filter (where acquisition_segment = 'VIP') as acq_vip,
    count(*) filter (where acquisition_segment = 'Regular') as acq_regular,
    count(*) filter (where acquisition_segment = 'Occasional') as acq_occasional
from segmented
group by rfm_segment
order by rfm_segment;
