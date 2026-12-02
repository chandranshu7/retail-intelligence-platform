"""Check that the Power BI deliverables only reference things that exist.

- Every `table[column]` in bi/dashboard_spec.md, bi/measures.dax and bi/README.md must exist in
  Postgres (Power BI table `forecast_x` = forecast.x; any other name = marts.<name>).
- Every `[Measure]` used in the spec tables or inside the DAX must be defined in measures.dax,
  and every measure must be hosted on a table that exists.

Exits 1 and lists the problems if anything is missing.
Run: python bi/check_fields.py
"""
import os
import re
import sys
from pathlib import Path

import psycopg

BI = Path(__file__).resolve().parent
COLUMN_REF = re.compile(r"(?<![\w'])'?([a-z][a-z0-9_]*)'?\[([a-z0-9_]+)\]")
MEASURE_DEF = re.compile(r"MEASURE\s+'([^']+)'\[([^\]]+)\]\s*=")
MEASURE_REF = re.compile(r"(?<![\w'\]])\[([^\[\]]+)\](?!\()")


def source_table(pbi_name):
    return ("forecast", pbi_name.removeprefix("forecast_")) if pbi_name.startswith("forecast_") else ("marts", pbi_name)


def main():
    e = os.environ
    with psycopg.connect(host=e.get("POSTGRES_HOST", "localhost"), port=e.get("POSTGRES_PORT", "5433"),
                         user=e["POSTGRES_USER"], password=e["POSTGRES_PASSWORD"], dbname=e["POSTGRES_DB"]) as conn:
        catalog = set(conn.execute(
            "select table_schema, table_name, column_name from information_schema.columns "
            "where table_schema in ('marts', 'forecast')").fetchall())
    tables = {(s, t) for s, t, _ in catalog}

    dax = (BI / "measures.dax").read_text()
    spec = (BI / "dashboard_spec.md").read_text()
    readme = (BI / "README.md").read_text()
    dax_code = "\n".join(line.split("//")[0] for line in dax.splitlines())  # drop comments

    problems = []
    defined = {}
    for host, name in MEASURE_DEF.findall(dax_code):
        defined[name] = host
        if source_table(host) not in tables:
            problems.append(f"measure [{name}] is hosted on unknown table '{host}'")

    columns_checked = set()
    for fname, text in [("measures.dax", dax_code), ("dashboard_spec.md", spec), ("README.md", readme)]:
        for table, column in COLUMN_REF.findall(text):
            columns_checked.add((table, column))
            if (*source_table(table), column) not in catalog:
                problems.append(f"{fname}: column {table}[{column}] not found in {'.'.join(source_table(table))}")

    # measure references: spec table rows, and DAX bodies (definitions themselves excluded)
    spec_rows = "\n".join(line for line in spec.splitlines() if line.startswith("|"))
    dax_bodies = MEASURE_DEF.sub("", dax_code)
    measures_used = set()
    for fname, text in [("dashboard_spec.md", spec_rows), ("measures.dax", dax_bodies)]:
        for name in MEASURE_REF.findall(text):
            if re.fullmatch(r"[a-z0-9_]+", name):
                continue  # a bare column name, already covered above
            measures_used.add(name)
            if name not in defined:
                problems.append(f"{fname}: measure [{name}] is not defined in measures.dax")

    print(f"Columns referenced: {len(columns_checked)} distinct, across "
          f"{len({t for t, _ in columns_checked})} tables")
    print(f"Measures defined: {len(defined)}; measures referenced: {len(measures_used)}")
    unused = sorted(set(defined) - measures_used)
    print(f"Measures defined but not used on any page: {', '.join(unused) or 'none'}")
    problems = sorted(set(problems))
    if problems:
        print(f"\nFAILED: {len(problems)} problem(s)")
        for p in problems:
            print("  -", p)
        return 1
    print("\nOK: every referenced column exists in Postgres and every referenced measure is defined.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
