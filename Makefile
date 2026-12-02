include .env
export

.PHONY: up down psql data dbt test forecast all

up:
	docker compose up -d --wait

down:
	docker compose down

psql:
	psql "postgresql://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@$(POSTGRES_HOST):$(POSTGRES_PORT)/$(POSTGRES_DB)"

data:     ; @echo "TODO: Phase 2/3"
dbt:      ; @echo "TODO: Phase 4"
test:     ; @echo "TODO: Phase 8"
forecast: ; @echo "TODO: Phase 6"
all: up data dbt test forecast
