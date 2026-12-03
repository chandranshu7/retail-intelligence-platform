"""ETL: reruns don't duplicate rows; a failed load rolls back and keeps the previous load.

Needs Postgres running (make up) and generated CSVs (make data / tests/test_generator.py).
"""
import shutil

import psycopg
import pytest

import load_raw


def raw_counts():
    with psycopg.connect(**load_raw.conn_args()) as conn:
        return {t: conn.execute(f"select count(*) from raw.{t}").fetchone()[0] for t in load_raw.EXPECTED}


def csv_counts():
    return {t: load_raw.csv_row_count(load_raw.OUT / f"{t}.csv", c) for t, c in load_raw.EXPECTED.items()}


def test_load_is_idempotent():
    assert load_raw.main() == 0
    first = raw_counts()
    assert first == csv_counts()
    assert load_raw.main() == 0
    assert raw_counts() == first


def test_failed_load_rolls_back(tmp_path, monkeypatch):
    assert load_raw.main() == 0
    before = raw_counts()
    for t in load_raw.EXPECTED:
        shutil.copy(load_raw.OUT / f"{t}.csv", tmp_path / f"{t}.csv")
    products = (tmp_path / "products.csv").read_text().splitlines(keepends=True)
    (tmp_path / "products.csv").write_text("".join(products[:-1]))  # loads first, one row short
    with (tmp_path / "sales.csv").open("a") as f:  # valid header, but a row COPY rejects
        f.write("only,three,fields\n")
    monkeypatch.setattr(load_raw, "OUT", tmp_path)
    with pytest.raises(psycopg.Error):
        load_raw.main()
    assert raw_counts() == before  # the shorter products load was rolled back with the failed sales load


def test_bad_header_is_rejected_before_loading(tmp_path, monkeypatch):
    for t in load_raw.EXPECTED:
        shutil.copy(load_raw.OUT / f"{t}.csv", tmp_path / f"{t}.csv")
    (tmp_path / "stores.csv").write_text("wrong,header\n")
    monkeypatch.setattr(load_raw, "OUT", tmp_path)
    assert load_raw.main() == 1
