# Data Model

Star schema in the `marts` schema, built by dbt (Phase 4). All money is **CAD**, pre-tax.
Dimensions are SCD Type 1 and use natural business keys; `date_key` is an integer `YYYYMMDD`.

## ERD

```mermaid
erDiagram
    dim_date ||--o{ fact_sales : "order_date_key"
    dim_product ||--o{ fact_sales : sku
    dim_customer ||--o{ fact_sales : customer_id
    dim_store ||--o{ fact_sales : store_id
    dim_discount_campaign ||--o{ fact_sales : campaign_id

    fact_sales ||--o{ fact_returns : sales_line_id
    dim_date ||--o{ fact_returns : "return_date_key"
    dim_product ||--o{ fact_returns : sku
    dim_store ||--o{ fact_returns : store_id

    dim_date ||--o{ fact_inventory_snapshot : "snapshot_date_key"
    dim_product ||--o{ fact_inventory_snapshot : sku
    dim_store ||--o{ fact_inventory_snapshot : store_id

    dim_date {
        int date_key PK "YYYYMMDD"
        date date
        int year
        int quarter
        int month
        text month_name
        int iso_week
        int day_of_week
        bool is_weekend
        text holiday_name "nullable: Black Friday, Valentine's, etc."
    }
    dim_product {
        text sku PK
        text product_name
        text category "Watch, Ring, Necklace, Bracelet, Earrings"
        text collection
        text brand_name
        text brand_tier "Entry luxury, Luxury, Haute"
        numeric unit_cost
        numeric msrp
        int lead_time_days
        date launch_date
    }
    dim_customer {
        text customer_id PK
        text segment "VIP, Regular, Occasional"
        text city
        text province
        date first_purchase_date
    }
    dim_store {
        text store_id PK
        text store_name
        text channel "Boutique, Online"
        text city
        text province
        date opened_date
    }
    dim_discount_campaign {
        text campaign_id PK "NONE = no campaign"
        text campaign_name
        text campaign_type "Seasonal, Clearance, Clienteling, None"
        numeric discount_pct
        date start_date
        date end_date
    }
    fact_sales {
        text sales_line_id PK
        text order_id "degenerate dim"
        int order_date_key FK
        text sku FK
        text customer_id FK
        text store_id FK
        text campaign_id FK
        int quantity
        numeric unit_price "list price at sale"
        numeric unit_cost "cost at sale"
        numeric discount_amount
        numeric gross_sales
        numeric net_revenue
        numeric cogs
        numeric gross_margin
        bool is_discounted
    }
    fact_returns {
        text return_id PK
        text sales_line_id FK
        int return_date_key FK
        text sku FK
        text store_id FK
        int quantity_returned
        numeric refund_amount
        text return_reason
    }
    fact_inventory_snapshot {
        int snapshot_date_key PK "week-ending Sunday"
        text sku PK
        text store_id PK
        int units_on_hand
        int units_received
        int units_returned "customer returns restocked"
        int units_sold
        bool is_stockout
    }
```

## Tables: grain and keys

| Table | Grain (one row per…) | Primary key | Notes |
|---|---|---|---|
| `dim_date` | calendar day | `date_key` | Covers the full data range. Holiday flags drive the seasonality analysis. |
| `dim_product` | SKU | `sku` | Brand attributes are folded in (no `dim_brand`). Cost and MSRP are current values. |
| `dim_customer` | customer | `customer_id` | `segment` is assigned at acquisition. RFM segments are derived later in Phase 5. Guest checkouts map to `customer_id = 'GUEST'`. |
| `dim_store` | store | `store_id` | Online is modelled as one store with `channel = 'Online'`. |
| `dim_discount_campaign` | campaign | `campaign_id` | A `NONE` row covers full-price sales, so `campaign_id` on the fact is never null. Ad-hoc staff discounts use `CLIENTELING`. |
| `fact_sales` | order line (one SKU on one order) | `sales_line_id` | `order_id` is kept as a degenerate dimension. `unit_cost` is copied at time of sale. |
| `fact_returns` | return line | `return_id` | Links back to the original sale line. `quantity_returned ≤` the sold quantity. |
| `fact_inventory_snapshot` | SKU × store × week (week ending Sunday) | (`snapshot_date_key`, `sku`, `store_id`) | Closing stock plus that week's receipts, restocked customer returns and sales. Closing = previous closing + received + returned − sold. |

## Business definitions

| Metric | Definition |
|---|---|
| **Gross sales** | `quantity × unit_price` (list price before discount) |
| **Discount amount** | Money taken off list price on the line. Total discount amount = revenue lost to discounts. |
| **Net revenue** | `gross_sales − discount_amount`. Excludes tax. |
| **Net revenue after returns** | `net_revenue − refund_amount` (refunds dated on the return date) |
| **COGS** | `quantity × unit_cost` |
| **Gross margin** | `net_revenue − cogs` |
| **Gross margin %** | `gross_margin / net_revenue` |
| **Discount rate** | `discount_amount / gross_sales`. Must be between 0 and 1. |
| **Return rate** | `units returned / units sold` (same period, by sale date) |
| **Sell-through %** | `units_sold / (opening units_on_hand + units_received + units_returned)` over the period |
| **Days of cover** | `units_on_hand / (units sold over the last 182 days ÷ 182)`, per SKU × store, at the latest weekly snapshot. Null when nothing sold in the window. Revised from 90 days in Phase 5 (DECISIONS #31). |
| **Stock-out** | `units_on_hand = 0` at the snapshot |
| **Reorder flag** | `days_of_cover < lead_time_days`: stock runs out before a new order could arrive. Revised in Phase 5 (DECISIONS #31). |
| **Stock-out with demand** | `units_on_hand = 0` and the item sold in the last 182 days |
| **Overstock flag** | `days_of_cover > 365`, or stock on hand with no sale in 182 days (dead stock). Revised in Phase 5 (DECISIONS #31). |
| **Demand trend** | units sold in the last 180 days ÷ the prior 180 days − 1 |
| **Underperformer** | Not launched in the last 360 days, and either declining (≥ 5 units in the prior 180 days and trend ≤ −30%) or 26-week sell-through in the bottom 20% of its brand tier |
| **Break-even lift** | `discount_amount / gross_margin` for a campaign's lines: extra volume needed to recover the margin given away |
| **Volume lift / incremental margin** | Difference-in-differences: treated product segments vs. all other segments, 28-day pre-window vs. campaign window. Flagged low-confidence when the control group sold < 100 units in either window. |

Thresholds were checked against the data distribution in Phase 5. See DECISIONS #31–#34 for what changed and why.

## Physical layout (dbt)

| Schema | Built from | Materialization | Contents |
|---|---|---|---|
| `raw` | `etl/load_raw.py` | tables (all TEXT) | Source values as loaded, including dirty records |
| `staging` | `dbt_project/models/staging` | views | Typed and cleaned `stg_*` models, plus `dq_rejected_records` (the quarantine audit trail) |
| `intermediate` | `dbt_project/models/intermediate` | views | `int_sales_lines` (line metrics), `int_customer_first_purchase` |
| `marts` | `dbt_project/models/marts` | tables | The star schema above, plus `kpi_*` marts (`models/marts/kpi`), which is what Power BI connects to |
| `dq_audit` | dbt `--store-failures` | tables | Rows that failed each dbt test |

Data-quality policy: see DECISIONS.md #25. Every injected dirty record is matched to the dbt test that caught it in the Phase 4 verification.
