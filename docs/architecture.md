# Architecture

```mermaid
flowchart LR
    subgraph py["Python (.venv)"]
        GEN["data_generation/generate.py<br/>seeded synthetic data + injected dirty records"]
        ETL["etl/load_raw.py<br/>header + row-count checks, one transaction"]
        FC["forecasting/forecast.py<br/>seasonal naive + 2 Ridge models, 12-month backtest"]
    end
    CSV[("data_generation/output/*.csv<br/>9 files, gitignored")]
    subgraph pg["PostgreSQL 16 (docker compose)"]
        RAW[("raw<br/>9 tables, all TEXT")]
        STG[("staging<br/>9 views: typed, cleaned,<br/>dq_rejected_records")]
        INT[("intermediate<br/>2 views")]
        MARTS[("marts<br/>star schema + 4 KPI tables")]
        DQ[("dq_audit<br/>stored test failures")]
        FCS[("forecast<br/>monthly_revenue, model_metrics")]
    end
    PBI["Power BI Desktop<br/>bi/: semantic model, DAX, dashboard spec"]
    SQLA["sql/analysis/<br/>8 analyses"]

    GEN --> CSV --> ETL --> RAW
    RAW -- dbt build --> STG --> INT --> MARTS
    STG -. tests .-> DQ
    MARTS -. tests .-> DQ
    MARTS --> FC --> FCS
    MARTS --> PBI
    FCS --> PBI
    MARTS --> SQLA
```

## Layers

| Layer | Tool | What it does | Rerun behaviour |
|---|---|---|---|
| Generate | Python, NumPy, pandas | 36 months of orders, returns, weekly inventory, campaigns, and 457 deliberately dirty records logged in `dirty_records.csv` | Seed 42: byte-identical output every run (tested) |
| Load | Python, psycopg COPY | CSVs into `raw` as TEXT, so bad values (e.g. `2024-02-30`) land and can be caught downstream | Truncate + COPY in one transaction; a failure rolls back (tested) |
| Transform | dbt-core 1.12 | `staging` types, dedupes and quarantines; `intermediate` computes line economics; `marts` is the star schema and KPI tables | Views and full-refresh tables; `extract_date` var keeps results independent of today's date |
| Test | dbt tests + pytest | 104 dbt tests (generic and 11 custom); failures stored in `dq_audit`. 24 pytest tests for generator, ETL and forecast | Raw-source tests warn (raw is dirty by design); mart tests error |
| Forecast | scikit-learn | Expanding-window backtest, then next-month forecast | Drops and recreates the `forecast` tables in one transaction |
| Serve | Power BI | Imports `marts` and `forecast` tables; measures from `bi/measures.dax` | `make bi-check` confirms every spec field exists |
| Automate | Make, GitHub Actions | `make all` = setup, up, data, dbt, test, forecast. CI runs the same command | Same code path locally and in CI |

## Design choices

The reasoning behind each choice, with alternatives, is in [DECISIONS.md](DECISIONS.md). The main ones:
- **Raw is all TEXT, typing happens in dbt.** The loader never rejects a value for being wrong; dbt decides whether to fix it (dedupe, null customer → `GUEST`) or quarantine it (`staging.dq_rejected_records`). All 457 injected dirty records are caught, with no false positives (Phase 4).
- **dbt owns the physical model.** There's no hand-written DDL; the marts are the star schema in [data_model.md](data_model.md).
- **The forecast writes to its own schema** so dbt never drops it, and nothing in `marts` depends on Python.
- **Reproducible by construction:** fixed seed, pinned package versions, a fixed `extract_date`, and Postgres in a container.

## What I'd do differently in production

- **Incremental loads, not full reloads.** Truncate-and-reload is fine for 250k rows. With real volumes I'd land files by date partition, load only new partitions, and make the large facts dbt `incremental` models keyed on `sales_line_id`.
- **Orchestration.** `make` runs steps in a fixed order with no retries, scheduling or alerting. I'd use Airflow, Dagster or dbt Cloud jobs, with each step as a task and failures paged to someone.
- **Real sources and change capture.** Data would come from the POS, e-commerce platform and ERP through CDC or vendor connectors (Fivetran, Airbyte), with source freshness checks (`dbt source freshness`).
- **Slowly changing dimensions.** Products and customers are SCD type 1 here, so a price or segment change rewrites history. I'd snapshot them (dbt snapshots, SCD type 2) so margin and segment reports reflect what was true at the time.
- **Data-quality monitoring, not just tests.** Tests stop a bad build; I'd also track row-count and distribution drift over time and alert on anomalies, and send quarantined records back to the source owners.
- **Secrets and access.** Credentials would come from a secrets manager, not `.env`. Power BI would connect through a gateway with a read-only role limited to `marts` and `forecast`, and customer data would have row-level security and PII masking.
- **Warehouse choice.** Postgres works at this size. For larger data and many concurrent BI users I'd consider a columnar warehouse (Snowflake, BigQuery, Redshift), keeping the dbt models largely as they are.
- **Forecast in a monitored pipeline.** I'd add prediction intervals, track live forecast error against actuals every month, and re-evaluate models only on months they haven't seen (see [forecasting.md](forecasting.md)).
- **CI/CD for dbt.** CI here rebuilds everything. In production I'd run `dbt build --select state:modified+` against a staging copy for each pull request and deploy to production only after merge.
- **Measured discount experiments.** The analyses show Black Friday and Summer Clearance can't be evaluated because nearly everything is discounted. In production I'd design holdouts (stores or SKUs left at full price) into the campaigns before they run.
