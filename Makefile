-include .env
export

PY := .venv/bin/python
DBT := .venv/bin/dbt
DBT_ARGS := --project-dir dbt_project --profiles-dir dbt_project

.PHONY: setup up down psql data dbt analysis bi-check test forecast all

setup:
	python3 -m venv .venv
	$(PY) -m pip install -q -r requirements.txt

up:
	docker compose up -d --wait

down:
	docker compose down

psql:
	psql "postgresql://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@$(POSTGRES_HOST):$(POSTGRES_PORT)/$(POSTGRES_DB)"

data:
	$(PY) data_generation/generate.py
	$(PY) etl/load_raw.py
dbt:
	$(DBT) build $(DBT_ARGS)
	$(DBT) docs generate $(DBT_ARGS)

# Runs every analysis query inside the Postgres container (no local psql needed)
analysis:
	@for f in sql/analysis/*.sql; do echo "=== $$f"; docker compose exec -T postgres psql -U $(POSTGRES_USER) -d $(POSTGRES_DB) -P pager=off -v ON_ERROR_STOP=1 < $$f || exit 1; done

test:     ; @echo "TODO: Phase 8"
forecast:
	$(PY) forecasting/forecast.py

# Checks every field in bi/dashboard_spec.md and bi/measures.dax exists in the marts
bi-check:
	$(PY) bi/check_fields.py
all: up data dbt test forecast
