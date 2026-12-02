-- Q2. How much revenue is lost to discounts, and which discounts are worth it?
-- Verdict uses the difference-in-differences estimate from marts.kpi_discount_campaign_impact
-- only where the control group is large enough; otherwise it says so.
-- Techniques: CASE classification over a KPI mart, GROUPING SETS for a grand total.
select
    coalesce(campaign_id, 'TOTAL') as campaign_id,
    case when campaign_id is not null then max(campaign_type) end as campaign_type,
    case when campaign_id is not null then max(round(100 * discount_pct)) end as discount_pct,
    round(sum(lost_revenue_to_discount)) as lost_revenue,
    round(100 * sum(gross_margin) / nullif(sum(net_revenue), 0), 1) as margin_pct,
    round(100 * sum(gross_margin + lost_revenue_to_discount) / nullif(sum(gross_sales), 0), 1) as full_price_margin_pct,
    round(100 * sum(lost_revenue_to_discount) / nullif(sum(gross_margin), 0)) as break_even_lift_pct,
    case when campaign_id is not null then max(round(100 * volume_lift)) end as measured_lift_pct,
    case when campaign_id is not null then max(round(incremental_gross_margin)) end as incremental_margin,
    case
        when campaign_id is null then null
        when bool_or(start_date is null) then 'no campaign window (always-on)'
        when bool_or(is_low_confidence is null) then 'not measurable: pre-window before data start'
        when bool_or(is_low_confidence) then 'not measurable: control group too small'
        when sum(incremental_gross_margin) > 0 then 'worth it'
        else 'not worth it'
    end as verdict
from marts.kpi_discount_campaign_impact
where campaign_id <> 'NONE'
group by grouping sets ((campaign_id), ())
order by grouping(campaign_id), min(start_date) nulls first, campaign_id;
