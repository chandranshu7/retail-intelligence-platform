-- One row per campaign: what the discount cost and what it bought.
--
-- Lost revenue = discount_amount on the campaign's lines.
-- Volume lift and incremental margin use a difference-in-differences estimate:
--   treated  = product segments (brand_tier × category) the campaign discounted, including SKUs
--              in those segments that did not sell; control = all other segments.
--              (Segment-level, so a SKU is never classed by whether it happened to sell.)
--   pre      = the 28 days before the campaign; during = the campaign dates.
--   control_ratio  = control daily units (during) / control daily units (pre)   -- seasonality
--   expected units = treated daily units (pre) × campaign days × control_ratio  -- counterfactual
--   volume_lift    = actual treated units / expected units − 1
--   incremental_gross_margin = actual treated margin − (treated daily margin (pre) × days × control_ratio)
-- break_even_lift = discount_amount / gross_margin: extra volume needed for the discounted lines to
--   earn the margin they would have earned at list price. Needs no control group.
-- Lift fields are null for NONE and CLIENTELING (no campaign window) and when the 28-day
-- pre-window starts before the data does.
-- is_low_confidence: the control group sold < 100 units in the pre or during window, so the
-- seasonality adjustment (control_ratio) is too noisy to trust.
with campaign_lines as (
    select
        campaign_id,
        count(*) as lines,
        sum(quantity) as units_sold,
        sum(gross_sales) as gross_sales,
        sum(discount_amount) as discount_amount,
        sum(net_revenue) as net_revenue,
        sum(gross_margin) as gross_margin
    from {{ ref('fact_sales') }}
    group by campaign_id
),

windows as (
    select campaign_id, start_date, end_date, (end_date - start_date + 1) as campaign_days
    from {{ ref('dim_discount_campaign') }}
    where start_date - 28 >= (select min(order_date) from {{ ref('fact_sales') }})  -- full pre-window only
),

treated_segments as (
    select distinct f.campaign_id, p.brand_tier, p.category
    from {{ ref('fact_sales') }} as f
    join windows as w on f.campaign_id = w.campaign_id
    join {{ ref('dim_product') }} as p on f.sku = p.sku
),

by_period as (
    select
        w.campaign_id,
        t.campaign_id is not null as is_treated,
        f.order_date >= w.start_date as is_during,
        sum(f.quantity) as units,
        sum(f.gross_margin) as gross_margin
    from windows as w
    join {{ ref('fact_sales') }} as f on f.order_date between w.start_date - 28 and w.end_date
    join {{ ref('dim_product') }} as p on f.sku = p.sku
    left join treated_segments as t
        on w.campaign_id = t.campaign_id and p.brand_tier = t.brand_tier and p.category = t.category
    group by 1, 2, 3
),

pivoted as (
    select
        w.campaign_id,
        w.campaign_days,
        (select count(*) from {{ ref('dim_product') }} as p
         join treated_segments as t on p.brand_tier = t.brand_tier and p.category = t.category
         where t.campaign_id = w.campaign_id) as treated_skus,
        sum(units) filter (where not is_treated and not is_during) as control_units_pre,
        sum(units) filter (where not is_treated and is_during) as control_units_during,
        sum(units) filter (where is_treated and is_during) as treated_units_during,
        sum(units) filter (where is_treated and not is_during) / 28.0 as treated_daily_units_pre,
        sum(gross_margin) filter (where is_treated and is_during) as treated_margin_during,
        sum(gross_margin) filter (where is_treated and not is_during) / 28.0 as treated_daily_margin_pre,
        (sum(units) filter (where not is_treated and is_during) / w.campaign_days::numeric)
            / nullif(sum(units) filter (where not is_treated and not is_during) / 28.0, 0) as control_ratio
    from windows as w
    left join by_period as b on w.campaign_id = b.campaign_id
    group by w.campaign_id, w.campaign_days
)

select
    c.campaign_id,
    c.campaign_name,
    c.campaign_type,
    c.discount_pct,
    c.start_date,
    c.end_date,
    p.campaign_days,
    p.treated_skus,
    coalesce(l.lines, 0) as lines,
    coalesce(l.units_sold, 0) as units_sold,
    coalesce(l.gross_sales, 0) as gross_sales,
    coalesce(l.discount_amount, 0) as lost_revenue_to_discount,
    coalesce(l.net_revenue, 0) as net_revenue,
    coalesce(l.gross_margin, 0) as gross_margin,
    l.gross_margin / nullif(l.net_revenue, 0) as gross_margin_pct,
    -- margin % the same lines would have earned at list price
    (l.gross_margin + l.discount_amount) / nullif(l.gross_sales, 0) as full_price_margin_pct,
    l.discount_amount / nullif(l.gross_margin, 0) as break_even_lift,
    p.control_units_pre,
    p.control_units_during,
    p.control_ratio,
    case when p.campaign_id is not null
        then coalesce(p.control_units_pre, 0) < 100 or coalesce(p.control_units_during, 0) < 100
    end as is_low_confidence,
    p.treated_daily_units_pre * p.campaign_days * p.control_ratio as expected_units_without_campaign,
    p.treated_units_during / nullif(p.treated_daily_units_pre * p.campaign_days * p.control_ratio, 0) - 1
        as volume_lift,
    p.treated_margin_during
        - p.treated_daily_margin_pre * p.campaign_days * p.control_ratio as incremental_gross_margin
from {{ ref('dim_discount_campaign') }} as c
left join campaign_lines as l on c.campaign_id = l.campaign_id
left join pivoted as p on c.campaign_id = p.campaign_id
