-include .env
export

PY := .venv/bin/python

.PHONY: setup up down psql data dbt test forecast all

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
	@echo "TODO: Phase 3 load into Postgres"
dbt:      ; @echo "TODO: Phase 4"
test:     ; @echo "TODO: Phase 8"
forecast: ; @echo "TODO: Phase 6"
all: up data dbt test forecast
