# Decisions

| # | Decision | Alternatives | Reason |
|---|----------|--------------|--------|
| 1 | Synthetic data only, fixed RNG seed | Public retail datasets | No real or confidential data; reproducible |
| 2 | Postgres 16 in Docker Compose, named volume `pgdata` | Local Postgres install | One-command setup from a clean clone |
| 3 | Container exposed on host port **5433** (configurable via `POSTGRES_PORT`) | Default 5432 | Dev machine already runs a local Postgres on 5432 |
| 4 | Credentials via `.env` (gitignored), template in `.env.example` | Hard-coded in compose | Keep secrets out of git |
| 5 | Brand attributes folded into `dim_product` (no `dim_brand`) | Separate `dim_brand` (snowflake) | Pure star; simpler Power BI relationships |
| 6 | Inventory snapshot is **weekly** (week ending Sunday), SKU × store | Daily | Luxury SKUs move slowly; ~7× fewer rows, enough for days of cover |
| 7 | `dim_store` with `channel` column; Online = one store | Separate `dim_channel` | Channel is a store attribute here; one less dimension |
| 8 | CAD only; natural business keys; `date_key` = int YYYYMMDD | Surrogate hash keys (dbt_utils) | Single synthetic source, SCD1 dims, keys are stable; no extra package |
| 9 | No hand-written DDL; dbt marts are the physical model | Separate DDL scripts | Avoid defining the schema twice |
| 10 | `campaign_id = 'NONE'` row for full-price sales; `GUEST` customer for guest checkouts | Nullable FKs | Non-null FKs keep relationships tests and BI joins simple |
| 11 | Days of cover on trailing 90-day sales; reorder if cover < lead time + 14d; overstock if > 180d | 28-day window, other thresholds | Slow-moving luxury SKUs make short windows noisy; thresholds revisited in Phase 5 |
| 12 | Data window 2023-12-01 → 2026-11-30 (36 months) | Jan 2023 – Dec 2025 | "Next month" forecast is a genuine Dec 2026 forecast |
| 13 | Medium scale: 300 SKUs, 15k customers, 4 stores, ~50k lines | Large (~200k lines) | Realistic for luxury, generates in ~1s, small CSVs, fast CI |
| 14 | Holidays emitted as `holidays.csv` by the generator | Compute in SQL / dbt seed | Moving holidays (Mother's Day, Black Friday) are trivial in Python; single source of truth |
| 15 | `first_purchase_date` derived in dbt from sales; raw customers carry `signup_date` | Generate it directly | Guarantees consistency with fact_sales |
| 16 | Campaign elasticities and eligibility rules not output | Publish them | Phase 5 must discover discount effects from the data, not read them |
| 17 | Dirty records logged in `dirty_records.csv` | No log | Lets Phase 4 prove exactly which bad records tests caught |
| 18 | Python venv `.venv` via `make setup` | Conda / system Python | Stdlib tool, no extra installer |
| 19 | Returned units go back into stock (same store, end of return week); snapshot gets `units_returned` | Not restocked (inspection/refurb) | Product owner decision: returns are resellable stock |
| 20 | Raw tables are all `TEXT` columns | Typed raw tables | Dirty values (e.g. `2024-02-30`) must land in raw so dbt tests can catch them; typing happens in staging |
| 21 | Reload = `CREATE IF NOT EXISTS` + `TRUNCATE` + `COPY`, one transaction | `DROP TABLE` + recreate; pandas `to_sql` | Rerun-safe without breaking dbt views that depend on raw; atomic; COPY is fast |
| 22 | `psycopg` 3 as the Postgres driver | SQLAlchemy + pandas | Smallest dependency that does COPY; no ORM needed |
| 23 | `dirty_records` also loaded into raw | Keep it as a CSV only | Lets Phase 4 join test failures to the injected-issue log in SQL |
| 24 | dbt-core 1.12.7 + dbt-postgres 1.11.0 | dbt v2 (announced by the CLI as the new default) | Stack specifies dbt-core; 1.12.7 is the current dbt-core release on PyPI |
| 25 | DQ policy — **fix**: dedupe exact duplicates, null `customer_id` → `GUEST`, trim/title-case category, null collection/city → `Unknown`. **Quarantine** (excluded from marts, listed in `staging.dq_rejected_records`): invalid/future dates, non-positive quantity, discount > gross, returns before sale | `abs()` negative quantities; quarantine everything | Fix only what is safely fixable; never guess unknowable values; keep an audit trail |
| 26 | Returns whose sale was quarantined are quarantined too (`sale_rejected`) | Keep them as orphans | Keeps `fact_returns → fact_sales` relationship intact |
| 27 | Schemas named exactly `staging`, `intermediate`, `marts` (overridden `generate_schema_name`) | dbt default `analytics_marts` | Clean names for Power BI |
| 28 | `extract_date` dbt var (2026-11-30) defines "future" | `current_date` | Reproducible: results don't change depending on the day you run it |
| 29 | Raw-source tests are severity `warn`; mart tests are `error`; failures stored in schema `dq_audit` | All errors | Raw is expected to be dirty; marts must be clean. Stored failures let us match caught rows to `raw.dirty_records` |
| 30 | No dbt packages (composite uniqueness via expression in a `unique` test) | dbt_utils | One less dependency; nothing needed it |
| 31 | Inventory: 182-day sales window; reorder = cover < lead time; overstock = cover > 365 or stock with no sale in 182 days | Phase 1 draft (90 days, cover < lead + 14, cover > 180) | Checked in Phase 5: a 90-day window left most luxury and haute positions without any sale, and the draft reorder rule flagged 62–86% of positions (there's no visibility of open supplier orders), which is too broad to act on |
| 32 | Campaign lift by difference-in-differences on product segments (tier × category), plus a low-confidence flag and break-even lift | SKU-level treatment; a naive before/after comparison | SKU-level treatment classified a SKU by whether it happened to sell, which inflated lift. Black Friday, Summer Clearance and Boxing Week discount almost everything, so there's no clean control; the flag says so instead of reporting noise. Break-even lift needs no control group. |
| 33 | Underperformer = declining (≥5 prior units, ≤ −30%) or bottom-20% sell-through **within tier**; new SKUs excluded | Absolute sell-through cut-off | Tiers turn at very different speeds (median 26-week sell-through for haute is far below entry). The relative flag always marks about 20% of each tier, and the docs say so. |
| 34 | Monthly KPI mart adds restocked returns' cost back (`gross_margin_after_returns`) | Refund-only adjustment | Returned units go back to stock (decision #19), so their COGS is reversed |
| 35 | `make analysis` runs SQL through `docker compose exec` | Require a local psql | Clean-clone users only need Docker |
| 36 | Forecast evaluated by expanding-window one-step-ahead backtest over the last 12 months | Single 24/12 train/test split | Lag-12 features use up the first 12 months; a single split would train on 12 rows. Rolling uses all past data at each point, still with no leakage |
| 37 | Models fixed up front (seasonal naive, two Ridge variants, alpha = 1.0); no tuning on test months | Grid search on the backtest | Tuning on the 12 test months would make the reported metrics optimistic |
| 38 | Forecast outputs in their own schema `forecast` (`monthly_revenue`, `model_metrics`), replaced on each run | Write into `marts` | dbt owns `marts`; a separate writer stays separate |
| 39 | Forecast-month promotions projected from last year's campaigns, skipping families already present that year | Assume no promotions | Campaigns recur yearly; without the skip, Black Friday 2025 shifted a year would create a phantom Dec 1, 2026 promo day |
| 40 | `dim_date.fiscal_year` (Dec–Nov) added to the mart | Calculated column in Power BI | Analyses and dashboard both use fiscal years; one definition in SQL |
| 41 | Measures delivered as one DAX query file (`DEFINE MEASURE` + `EVALUATE` smoke test) for DAX query view "Update model with changes" | One measure per file; Tabular Editor script | Microsoft-documented way to add many measures at once in Power BI Desktop; the smoke test validates them on paste |
| 42 | Forecast tables not related to `dim_date` | Extend dim_date into the future | The forecast month sits past the extract date; extending dim_date would add future dates to every other visual |
| 43 | `bi/check_fields.py` validates column and measure references against `information_schema` (`make bi-check`) | Manual review | The Phase 7 requirement is that every spec field exists; DAX syntax itself can only be validated inside Power BI |
| 44 | CI runs the same `make all` as a local clean clone (Postgres via docker compose on the runner) | GitHub Actions `services:` Postgres container and separate steps | One code path: if CI is green, the documented local command works too |
| 45 | `make all` includes `make setup` | Require `make setup` first | One command from a clean clone; rerunning `setup` on an existing venv is harmless |
| 46 | ETL tests run against the live database (`raw` schema) and reload the same CSVs | A separate test database | Idempotency and rollback can only be shown on real Postgres; reloading identical data leaves dbt results unchanged |
