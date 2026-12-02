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
