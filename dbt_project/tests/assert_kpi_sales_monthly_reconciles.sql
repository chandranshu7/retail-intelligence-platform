-- The monthly KPI mart must add up to the facts it summarises (1 cent tolerance).
with kpi as (
    select sum(units_sold) as units, sum(net_revenue) as net, sum(gross_margin) as gm,
           sum(units_returned) as ret_units, sum(refund_amount) as refunds
    from {{ ref('kpi_sales_monthly') }}
),

facts as (
    select
        (select sum(quantity) from {{ ref('fact_sales') }}) as units,
        (select sum(net_revenue) from {{ ref('fact_sales') }}) as net,
        (select sum(gross_margin) from {{ ref('fact_sales') }}) as gm,
        (select sum(quantity_returned) from {{ ref('fact_returns') }}) as ret_units,
        (select sum(refund_amount) from {{ ref('fact_returns') }}) as refunds
)

select
    kpi.units as kpi_units, facts.units as fact_units, kpi.net as kpi_net, facts.net as fact_net,
    kpi.gm as kpi_gm, facts.gm as fact_gm, kpi.ret_units as kpi_ret_units, facts.ret_units as fact_ret_units,
    kpi.refunds as kpi_refunds, facts.refunds as fact_refunds
from kpi cross join facts
where kpi.units <> facts.units
   or abs(kpi.net - facts.net) > 0.01
   or abs(kpi.gm - facts.gm) > 0.01
   or kpi.ret_units <> facts.ret_units
   or abs(kpi.refunds - facts.refunds) > 0.01
