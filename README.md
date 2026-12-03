# Retail Intelligence & Revenue Optimization Platform

End-to-end analytics platform for a fictional luxury watch & jewellery retailer (synthetic data only).

## Business questions
1. Which products and brands generate the most revenue and profit?
2. How much revenue is lost to discounts, and which discounts are worth it?
3. Which products underperform?
4. What inventory needs replenishment, and what is overstocked?
5. What will next month's revenue look like?

## Stack
Python 3.11+, Pandas, PostgreSQL 16, dbt-core + dbt-postgres, scikit-learn, Docker Compose, GitHub Actions, pytest. BI: Power BI.

## How to run
One command from a clean clone (needs Docker and Python 3.11+):
```bash
cp .env.example .env
make all     # setup, up, data, dbt, test, forecast
```
Or step by step:
```bash
cp .env.example .env
make setup   # create .venv and install pinned Python deps
make up      # start Postgres 16 (host port 5433)
make data    # generate seeded CSVs, then load them into the Postgres `raw` schema (rerun-safe)
make dbt     # dbt build (models + tests) and dbt docs generate
make analysis  # run the 8 SQL analyses in sql/analysis/ (insights: sql/analysis/README.md)
make forecast  # backtest models and forecast next month into the `forecast` schema (see docs/forecasting.md)
make bi-check  # verify every field in the Power BI spec exists in the marts (see bi/README.md)
make test    # pytest: generator determinism/schema, ETL idempotency and rollback, forecast metrics (needs `make up` and `make data`)
make psql    # open a psql shell
```
Browse dbt docs: `.venv/bin/dbt docs serve --project-dir dbt_project --profiles-dir dbt_project`.
CI ([.github/workflows/ci.yml](.github/workflows/ci.yml)) runs `make all` on every push and pull request.
Data generation assumptions: [docs/data_generation.md](docs/data_generation.md).

## Architecture
TODO

## Data model
TODO

## Key findings
TODO (real numbers only)

## Limitations
TODO

## Future work
TODO
