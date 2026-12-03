"""Load generated CSVs into the Postgres `raw` schema.

- Every column is TEXT: raw keeps source values as-is (including dirty ones); dbt staging does the typing.
- Idempotent: each table is created if missing, truncated and reloaded, all in one transaction.
  A rerun replaces the data; a failure rolls back and leaves the previous load intact.
- Validation: CSV headers must match the expected columns before anything is loaded, and the
  loaded row count must equal the CSV row count.

Connection settings come from POSTGRES_* environment variables (see .env.example).
Run: python etl/load_raw.py
"""
import csv
import logging
import os
import sys
from pathlib import Path

import psycopg
from psycopg import sql

OUT = Path(__file__).resolve().parents[1] / "data_generation" / "output"
EXPECTED = {
    "products": ["sku", "product_name", "category", "collection", "brand_name", "brand_tier",
                 "unit_cost", "msrp", "lead_time_days", "launch_date"],
    "customers": ["customer_id", "segment", "city", "province", "signup_date"],
    "stores": ["store_id", "store_name", "channel", "city", "province", "opened_date"],
    "campaigns": ["campaign_id", "campaign_name", "campaign_type", "discount_pct", "start_date", "end_date"],
    "holidays": ["holiday_date", "holiday_name"],
    "sales": ["sales_line_id", "order_id", "order_date", "sku", "customer_id", "store_id", "campaign_id",
              "quantity", "unit_price", "unit_cost", "discount_amount"],
    "returns": ["return_id", "sales_line_id", "return_date", "sku", "store_id", "quantity_returned",
                "refund_amount", "return_reason"],
    "inventory_snapshots": ["snapshot_date", "sku", "store_id", "units_on_hand", "units_received",
                            "units_returned", "units_sold"],
    "dirty_records": ["table_name", "record_id", "issue"],
}
log = logging.getLogger("load_raw")


def csv_row_count(path, expected_cols):
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != expected_cols:
            raise ValueError(f"{path.name}: header {header} != expected {expected_cols}")
        return sum(1 for _ in reader)


def conn_args():
    env = os.environ
    return dict(host=env.get("POSTGRES_HOST", "localhost"), port=env.get("POSTGRES_PORT", "5433"),
                user=env["POSTGRES_USER"], password=env["POSTGRES_PASSWORD"], dbname=env["POSTGRES_DB"])


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        counts = {t: csv_row_count(OUT / f"{t}.csv", cols) for t, cols in EXPECTED.items()}
    except (FileNotFoundError, ValueError) as e:
        log.error("CSV validation failed: %s (run the generator first?)", e)
        return 1
    log.info("CSV headers OK for %d files", len(counts))

    with psycopg.connect(**conn_args()) as conn:  # commits on success, rolls back on any exception
        conn.execute("CREATE SCHEMA IF NOT EXISTS raw")
        for table, cols in EXPECTED.items():
            ident = sql.Identifier("raw", table)
            conn.execute(sql.SQL("CREATE TABLE IF NOT EXISTS {} ({})").format(
                ident, sql.SQL(", ").join(sql.SQL("{} text").format(sql.Identifier(c)) for c in cols)))
            existing = [r[0] for r in conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = 'raw' AND table_name = %s "
                "ORDER BY ordinal_position", (table,))]
            if existing != cols:
                raise RuntimeError(f"raw.{table} columns {existing} != expected {cols}; "
                                   f"drop it (DROP TABLE raw.{table} CASCADE) and rerun")
            conn.execute(sql.SQL("TRUNCATE {}").format(ident))
            with conn.cursor().copy(sql.SQL("COPY {} FROM STDIN WITH (FORMAT csv, HEADER true)").format(ident)) as cp, \
                    (OUT / f"{table}.csv").open("rb") as f:
                while chunk := f.read(1 << 20):
                    cp.write(chunk)
            loaded = conn.execute(sql.SQL("SELECT count(*) FROM {}").format(ident)).fetchone()[0]
            if loaded != counts[table]:
                raise RuntimeError(f"raw.{table}: loaded {loaded} rows but CSV has {counts[table]}")
            log.info("raw.%-20s %8d rows loaded = %8d CSV rows  OK", table, loaded, counts[table])
    log.info("Load committed: %d tables, %d rows", len(counts), sum(counts.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
