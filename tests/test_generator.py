"""Generator: same seed -> byte-identical CSVs; CSVs match the schema the ETL expects."""
import csv
import hashlib
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from load_raw import EXPECTED, OUT, csv_row_count

ROOT = Path(__file__).resolve().parents[1]


def run_generator():
    subprocess.run([sys.executable, str(ROOT / "data_generation" / "generate.py")], check=True, capture_output=True)
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob("*.csv"))}


@pytest.fixture(scope="module")
def first_run():
    return run_generator()


def test_deterministic(first_run):
    assert first_run == run_generator()


def test_writes_every_expected_file(first_run):
    assert set(first_run) == {f"{t}.csv" for t in EXPECTED}


@pytest.mark.parametrize("table", EXPECTED)
def test_header_and_rows(first_run, table):
    assert csv_row_count(OUT / f"{table}.csv", EXPECTED[table]) > 0  # raises on a header mismatch


def read(table):
    with (OUT / f"{table}.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def test_dirty_records_injected(first_run):
    issues = Counter(r["issue"] for r in read("dirty_records"))
    for issue in ["duplicate_row", "null_customer_id", "negative_quantity", "invalid_date", "future_date",
                  "discount_exceeds_gross", "return_before_sale"]:
        assert issues[issue] > 0, issue


def test_clean_sales_inside_data_window(first_run):
    dirty = {r["record_id"] for r in read("dirty_records") if r["issue"] in ("invalid_date", "future_date")}
    dates = [r["order_date"] for r in read("sales") if r["sales_line_id"] not in dirty]
    assert min(dates) >= "2023-12-01" and max(dates) <= "2026-11-30"


def test_keys_unique_apart_from_injected_duplicates(first_run):
    dup = Counter(r["sales_line_id"] for r in read("sales"))
    injected = {r["record_id"] for r in read("dirty_records") if r["table_name"] == "sales" and r["issue"] == "duplicate_row"}
    assert {k for k, n in dup.items() if n > 1} == injected
