-- Q2. Where do discount dollars go? Split of all discount spend by campaign type, then the
-- always-on clienteling discount by customer segment.
-- Techniques: window share of total, FILTER aggregates, join to dimensions.
select
    c.campaign_type,
    count(*) filter (where f.is_discounted) as discounted_lines,
    round(sum(f.discount_amount)) as discount_given,
    round(100 * sum(f.discount_amount) / sum(sum(f.discount_amount)) over (), 1) as share_of_all_discount_pct,
    round(100 * sum(f.discount_amount) / nullif(sum(f.gross_sales), 0), 1) as avg_discount_depth_pct
from marts.fact_sales as f
join marts.dim_discount_campaign as c on f.campaign_id = c.campaign_id
where c.campaign_type <> 'None'
group by 1
order by discount_given desc;

select
    cu.segment,
    count(*) filter (where f.campaign_id = 'CLIENTELING') as clienteling_lines,
    round(sum(f.discount_amount) filter (where f.campaign_id = 'CLIENTELING')) as clienteling_discount,
    round(100.0 * count(*) filter (where f.campaign_id = 'CLIENTELING') / count(*), 1) as pct_of_segment_lines,
    round(100 * sum(f.discount_amount) filter (where f.campaign_id = 'CLIENTELING') / sum(f.net_revenue), 2)
        as pct_of_segment_net_revenue
from marts.fact_sales as f
join marts.dim_customer as cu on f.customer_id = cu.customer_id
group by 1
order by clienteling_discount desc nulls last;
