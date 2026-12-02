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
```bash
cp .env.example .env
make up      # start Postgres 16 (host port 5433)
make psql    # open a psql shell
```
TODO: `make data`, `make dbt`, `make test`, `make forecast` (later phases).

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
