# Power BI layer

This folder holds everything needed to build the dashboard in Power BI Desktop:

| File | Purpose |
|---|---|
| `README.md` (this file) | Connecting Power BI to Postgres, and the semantic model (tables, relationships, settings) |
| [measures.dax](measures.dax) | Every DAX measure. Paste it into DAX query view to add them all at once |
| [dashboard_spec.md](dashboard_spec.md) | The five report pages, with every visual, field and filter |
| [check_fields.py](check_fields.py) | Checks that every field in the spec and the DAX file exists in Postgres (`make bi-check`) |
| `screenshots/` | Screenshots of the built report go here |

> **Status:** the `.pbix` report has **not been built yet**. These files are the specification for building it. No dashboard is claimed to exist until screenshots are added to `screenshots/`.

## 1. Prepare the data

```bash
make up && make data && make dbt && make forecast
```

## 2. Connect Power BI Desktop to Postgres

Power BI Desktop has included the Npgsql provider for PostgreSQL since December 2019 ([Microsoft docs](https://learn.microsoft.com/en-us/power-query/connectors/postgresql)), so there's nothing else to install.

1. **Home → Get data → PostgreSQL database.**
2. **Server:** `localhost:5433`. **Database:** `retail`. **Data connectivity mode:** Import.
3. **Credentials:** choose the **Database** tab and use `POSTGRES_USER` and `POSTGRES_PASSWORD` from your `.env`.
4. **Encryption:** the local container doesn't use SSL. If Power BI says it can't connect with encryption, accept the unencrypted connection. That's fine for a local container; don't do it with a shared or production database.
5. In the Navigator, tick the 14 tables listed in section 3 (schemas `marts` and `forecast`), then **Transform data**.
6. **Rename each query** to the Power BI name in the table below. Power BI prefixes the schema name, so `marts.fact_sales` loads as something like `marts fact_sales`. The DAX and the spec use the names below.
7. **Close & Apply.**

**Docker on a Mac, Power BI on Windows:** Power BI Desktop is Windows-only. If it runs in a Windows VM or on another PC, `localhost` points at that Windows machine, not at Docker. Use the Mac's IP address instead (for example `192.168.x.x:5433`). Docker publishes the port on all interfaces (`0.0.0.0:5433`), but the Mac firewall must allow incoming connections.

## 3. Semantic model

### Tables

| Power BI name | Source | Grain | Role |
|---|---|---|---|
| `dim_date` | `marts.dim_date` | day | Date dimension: **mark as date table** on `dim_date[date]` |
| `dim_product` | `marts.dim_product` | SKU | Dimension (brand attributes included) |
| `dim_customer` | `marts.dim_customer` | customer (+ GUEST) | Dimension |
| `dim_store` | `marts.dim_store` | store | Dimension (channel included) |
| `dim_discount_campaign` | `marts.dim_discount_campaign` | campaign | Dimension |
| `fact_sales` | `marts.fact_sales` | order line | Fact |
| `fact_returns` | `marts.fact_returns` | return line | Fact |
| `fact_inventory_snapshot` | `marts.fact_inventory_snapshot` | SKU × store × week | Fact (semi-additive stock) |
| `kpi_sales_monthly` | `marts.kpi_sales_monthly` | month × SKU | KPI mart |
| `kpi_discount_campaign_impact` | `marts.kpi_discount_campaign_impact` | campaign | KPI mart |
| `kpi_product_performance` | `marts.kpi_product_performance` | SKU | KPI mart |
| `kpi_inventory_status` | `marts.kpi_inventory_status` | SKU × store (latest week) | KPI mart |
| `forecast_monthly_revenue` | `forecast.monthly_revenue` | month × model | Forecast output |
| `forecast_model_metrics` | `forecast.model_metrics` | model | Forecast output |

### Relationships
All are many-to-one, with a single cross-filter direction (the dimension filters the fact), unless the table says otherwise. Turn off auto-detected relationships and create these explicitly.

| From (many) | To (one) |
|---|---|
| `fact_sales[order_date_key]` | `dim_date[date_key]` |
| `fact_sales[sku]` | `dim_product[sku]` |
| `fact_sales[customer_id]` | `dim_customer[customer_id]` |
| `fact_sales[store_id]` | `dim_store[store_id]` |
| `fact_sales[campaign_id]` | `dim_discount_campaign[campaign_id]` |
| `fact_returns[return_date_key]` | `dim_date[date_key]` |
| `fact_returns[sku]` | `dim_product[sku]` |
| `fact_returns[store_id]` | `dim_store[store_id]` |
| `fact_inventory_snapshot[snapshot_date_key]` | `dim_date[date_key]` |
| `fact_inventory_snapshot[sku]` | `dim_product[sku]` |
| `fact_inventory_snapshot[store_id]` | `dim_store[store_id]` |
| `kpi_sales_monthly[month_start]` | `dim_date[date]` |
| `kpi_sales_monthly[sku]` | `dim_product[sku]` |
| `kpi_product_performance[sku]` | `dim_product[sku]` (one-to-one) |
| `kpi_inventory_status[sku]` | `dim_product[sku]` |
| `kpi_inventory_status[store_id]` | `dim_store[store_id]` |
| `kpi_discount_campaign_impact[campaign_id]` | `dim_discount_campaign[campaign_id]` (one-to-one) |
| `forecast_monthly_revenue[model]` | `forecast_model_metrics[model]` |

- **Forecast tables:** `forecast_monthly_revenue` is deliberately **not** related to `dim_date`, because its forecast row (2026-12-01) is after the last date in `dim_date` (2026-11-30). Use `forecast_monthly_revenue[month_start]` as its own axis.
- **No fact-to-fact links:** returns relate to sales only through the shared dimensions.

### Model settings
- **Date table:** mark `dim_date` as the date table, using `dim_date[date]`.
- **Sort by column:** sort `dim_date[month_name]` by `dim_date[month]`.
- **Hide technical keys:** `fact_*[*_date_key]` and `dim_date[date_key]`.
- **Formats:** money measures as Currency (CAD, 0 decimals); `%` and `Rate` measures as Percentage (1 decimal).
- **Measures:** open **DAX query view**, paste [measures.dax](measures.dax), click **Run** (the smoke test returns one row per fiscal year), then click **Update model with changes**.

## 4. Refresh
After rerunning the pipeline (`make data dbt forecast`), use **Home → Refresh** in Power BI Desktop.
