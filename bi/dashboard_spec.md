# Dashboard specification

Five pages, one per business question. Notation:
- `<table>[<column>]` is a column from the semantic model ([bi/README.md](README.md)).
- `[<Measure>]` is a measure from [measures.dax](measures.dax).

`make bi-check` confirms that every column exists in Postgres and every measure is defined.

**Shared slicers** (synced across pages 1–4 with *View → Sync slicers*):
- `dim_date[fiscal_year]`
- `dim_store[channel]`
- `dim_store[store_name]`
- `dim_product[brand_tier]`

**Theme:** one accent colour for "actual", a second for comparisons (prior year, baseline). Red is reserved for flags (stock-outs, overstock, underperformers).

---

## Page 1: Executive Summary
*Question: how is the business doing?*

| # | Visual | Fields | Notes |
|---|---|---|---|
| 1.1 | KPI card | [Net Revenue], with [Net Revenue YoY %] as the reference label | |
| 1.2 | KPI card | [Gross Margin %] | |
| 1.3 | KPI card | [Discount Rate] | |
| 1.4 | KPI card | [Return Rate] | |
| 1.5 | KPI card | [Orders], with [Average Order Value] as the reference label | |
| 1.6 | Line chart | X: `dim_date[month_start_date]`. Y: [Net Revenue], [Net Revenue PY] | Monthly trend vs. prior year |
| 1.7 | Clustered column | X: `dim_date[fiscal_year]`. Y: [Net Revenue]. Tooltip: [Gross Margin %], [Net Revenue YoY %] | |
| 1.8 | Donut | Legend: `dim_store[channel]`. Values: [Net Revenue] | Boutique vs. online |
| 1.9 | Table | Rows: `dim_product[brand_name]`. Values: [Net Revenue], [Gross Margin], [Gross Margin %], [Net Revenue YoY %] | Conditional formatting on YoY % |

**Page filters:** none beyond the shared slicers.

## Page 2: Brand & Product Profitability
*Question: which products and brands generate the most revenue and profit?*

| # | Visual | Fields | Notes |
|---|---|---|---|
| 2.1 | Scatter | X: [Net Revenue]. Y: [Gross Margin %]. Size: [Units Sold]. Details: `dim_product[brand_name]`. Legend: `dim_product[brand_tier]` | Shows the volume vs. margin trade-off by brand |
| 2.2 | Stacked column | X: `dim_date[fiscal_year]`. Y: [Gross Margin]. Legend: `dim_product[brand_name]` | |
| 2.3 | Matrix | Rows: `dim_product[brand_name]`, `dim_product[category]`. Columns: `dim_date[fiscal_year]`. Values: [Net Revenue], [Gross Margin %] | Drill from brand to category |
| 2.4 | Table (top 20 SKUs by margin) | `dim_product[sku]`, `dim_product[product_name]`, `dim_product[brand_tier]`, [Gross Margin], [Net Revenue], [Units Sold] | Visual filter: Top N = 20 by [Gross Margin] |
| 2.5 | Line chart | X: `kpi_sales_monthly[month_start]`. Y: sum of `kpi_sales_monthly[gross_margin_after_returns]`. Legend: `kpi_sales_monthly[brand_tier]` | Margin after returns by tier |
| 2.6 | Table | `dim_customer[segment]`, [Active Customers], [Net Revenue], [Average Order Value] | Value by acquisition segment |

**Page filters:** `dim_customer[segment]` slicer.

## Page 3: Discount Impact
*Question: how much revenue is lost to discounts, and which discounts are worth it?*

| # | Visual | Fields | Notes |
|---|---|---|---|
| 3.1 | KPI card | [Discount Amount] | Total revenue given away |
| 3.2 | KPI card | [Discounted Sales Share] | |
| 3.3 | KPI card | [Measured Incremental Margin] | Only campaigns with enough comparison data to measure |
| 3.4 | Clustered bar | Y: `dim_discount_campaign[campaign_type]`. X: [Discount Amount] | Seasonal vs. clienteling vs. clearance |
| 3.5 | Table (campaign scorecard) | `kpi_discount_campaign_impact[campaign_id]`, `kpi_discount_campaign_impact[discount_pct]`, [Lost Revenue to Discount], `kpi_discount_campaign_impact[gross_margin_pct]`, `kpi_discount_campaign_impact[full_price_margin_pct]`, `kpi_discount_campaign_impact[break_even_lift]`, `kpi_discount_campaign_impact[volume_lift]`, `kpi_discount_campaign_impact[incremental_gross_margin]`, `kpi_discount_campaign_impact[is_low_confidence]` | Grey out rows where `is_low_confidence` is true; green or red on incremental margin |
| 3.6 | Clustered column | X: `kpi_discount_campaign_impact[campaign_id]`. Y: `kpi_discount_campaign_impact[break_even_lift]`, `kpi_discount_campaign_impact[volume_lift]` | Measured lift vs. the bar it must clear |
| 3.7 | Matrix | Rows: `dim_customer[segment]`. Columns: `dim_discount_campaign[campaign_type]`. Values: [Discount Amount] | Where clienteling spend goes |

**Page filters:** visual 3.5 and 3.6 exclude `kpi_discount_campaign_impact[campaign_id]` = NONE.

## Page 4: Inventory
*Question: what needs replenishing, and what is overstocked?*

| # | Visual | Fields | Notes |
|---|---|---|---|
| 4.1 | KPI card | [Stock at Cost] | Latest week |
| 4.2 | KPI card | [Overstock at Cost], with [Overstock Share of Capital] as the reference label | |
| 4.3 | KPI card | [Stock-outs with Demand] | |
| 4.4 | KPI card | [Reorder Flags] | |
| 4.5 | Clustered bar | Y: `dim_store[store_name]`. X: [Overstock at Cost], [Stock at Cost] | |
| 4.6 | Line chart | X: `dim_date[month_start_date]`. Y: [Stock-out Rate]. Legend: `dim_product[brand_tier]` | History from the weekly snapshots |
| 4.7 | Table (reorder list) | `kpi_inventory_status[sku]`, `dim_product[product_name]`, `kpi_inventory_status[store_id]`, `kpi_inventory_status[units_on_hand]`, `kpi_inventory_status[days_of_cover]`, `kpi_inventory_status[lead_time_days]`, `kpi_inventory_status[is_stockout_with_demand]` | Visual filter: `kpi_inventory_status[is_reorder]` = True. Sort by days of cover ascending |
| 4.8 | Table (overstock list) | `kpi_inventory_status[sku]`, `dim_product[product_name]`, `kpi_inventory_status[store_id]`, `kpi_inventory_status[units_on_hand]`, `kpi_inventory_status[days_of_cover]`, `kpi_inventory_status[inventory_value_at_cost]` | Visual filter: `kpi_inventory_status[is_overstock]` = True. Sort by value descending |
| 4.9 | Table (underperformers) | `kpi_product_performance[sku]`, `kpi_product_performance[product_name]`, `kpi_product_performance[demand_trend_pct]`, `kpi_product_performance[sell_through_26w]`, `kpi_product_performance[units_on_hand]`, `kpi_product_performance[inventory_value_at_cost]` | Visual filter: `kpi_product_performance[is_underperformer]` = True. Card above it: [Underperforming SKUs], [Underperformer Stock at Cost], [Underperformer Revenue Share] |
| 4.10 | Line chart | X: `dim_date[month_start_date]`. Y: [Sell-through %], [Units On Hand] (secondary axis) | |

**Page filters:** `dim_product[category]` slicer.

## Page 5: Forecast
*Question: what will next month's revenue look like?* This page doesn't use the shared slicers, because the forecast is company-level.

| # | Visual | Fields | Notes |
|---|---|---|---|
| 5.1 | KPI card | [Next Month Forecast] | Filtered to `forecast_monthly_revenue[model]` = seasonal_naive (the best backtest MAE) |
| 5.2 | Line chart | X: `forecast_monthly_revenue[month_start]`. Y: [Actual Revenue], [Backtest Prediction], [Next Month Forecast]. Legend: `forecast_monthly_revenue[model]` | Actuals, the 12 backtest months, then the forecast point |
| 5.3 | Table (model scorecard) | `forecast_model_metrics[model]`, `forecast_model_metrics[mae]`, `forecast_model_metrics[mape]`, `forecast_model_metrics[n_test_months]`, `forecast_model_metrics[beats_baseline_mae]` | Text box: "Neither ML model beats the seasonal-naive baseline" (from docs/forecasting.md) |
| 5.4 | Column chart | X: `forecast_monthly_revenue[month_start]`. Y: average of `forecast_monthly_revenue[pct_error]`. Legend: `forecast_monthly_revenue[model]` | Visual filter: `forecast_monthly_revenue[kind]` = backtest |
| 5.5 | Slicer | `forecast_monthly_revenue[model]` | |
| 5.6 | KPI card | [Backtest MAPE] | Responds to the model slicer |

**Page filters:** none.
