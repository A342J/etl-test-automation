"""Test fixtures: build the source extract and run the ETL into a fresh warehouse.

Set ETL_DEFECTS=1 to run the suite against the ETL with injected bugs.
"""
import os
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from etl import etl_job, generate_source  # noqa: E402

SRC = (ROOT / "source_data").as_posix()


@pytest.fixture(scope="session")
def wh(tmp_path_factory):
    if not (ROOT / "source_data" / "orders.csv").exists():
        generate_source.generate()
    target = tmp_path_factory.mktemp("wh") / "warehouse.duckdb"
    etl_job.run(target, defects=os.getenv("ETL_DEFECTS") == "1")
    con = duckdb.connect(str(target), read_only=True)
    # Source tables as views, so every test compares the target with the source (the test oracle).
    for name in ("customers", "orders", "order_items", "fx_rates"):
        con.execute(f"create temp view src_{name} as select * from read_csv_auto('{SRC}/{name}.csv')")
    yield con
    con.close()


def scalar(con, sql):
    return con.execute(sql).fetchone()[0]
