# Decisions

| # | Decision | Alternatives | Reason |
|---|----------|--------------|--------|
| 1 | Synthetic data only, fixed RNG seed | Public retail datasets | No real or confidential data; reproducible |
| 2 | Postgres 16 in Docker Compose, named volume `pgdata` | Local Postgres install | One-command setup from a clean clone |
| 3 | Container exposed on host port **5433** (configurable via `POSTGRES_PORT`) | Default 5432 | Dev machine already runs a local Postgres on 5432 |
| 4 | Credentials via `.env` (gitignored), template in `.env.example` | Hard-coded in compose | Keep secrets out of git |
