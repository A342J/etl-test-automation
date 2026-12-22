"""The ETL job under test: loads the source CSVs into a DuckDB warehouse.

Target model (see mapping/source_to_target_mapping.csv for every rule):
  dim_customer   one row per customer (latest version), cleaned names, lower-case
                 email, upper-case country code
  fact_order     one row per order: gross amount, discount, net amount in local
                 currency and USD, standardised status, is_cancelled flag

Run with --defects to switch on realistic bugs. The test suite must catch every one.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source_data"
DEFAULT_TARGET = ROOT / "warehouse" / "warehouse.duckdb"

DIM_CUSTOMER = """
create or replace table dim_customer as
with ranked as (
    select *, row_number() over (partition by customer_id order by updated_at desc) as rn
    from read_csv_auto('{src}/customers.csv')
)
select
    customer_id,
    trim(first_name)                          as first_name,
    trim(last_name)                           as last_name,
    trim(first_name) || ' ' || trim(last_name) as full_name,
    lower(email)                              as email,
    upper(country_code)                       as country_code,
    cast(updated_at as timestamp)             as valid_from
from ranked
where rn = 1
"""

FACT_ORDER = """
create or replace table fact_order as
with items as (
    select order_id, sum(quantity * unit_price) as gross_amount, count(*) as item_count
    from read_csv_auto('{src}/order_items.csv')
    group by order_id
)
select
    o.order_id,
    o.customer_id,
    cast(o.order_ts as timestamp)                         as order_ts,
    cast(o.order_ts as date)                              as order_date,
    case upper(o.status)
        when 'PAID' then 'PAID' when 'SHIPPED' then 'SHIPPED'
        when 'DELIVERED' then 'DELIVERED' when 'CANCELLED' then 'CANCELLED'
        else 'UNKNOWN' end                                as order_status,
    upper(o.status) = 'CANCELLED'                         as is_cancelled,
    o.currency,
    i.item_count,
    round(i.gross_amount, 2)                              as gross_amount,
    o.discount_pct,
    round(i.gross_amount * (1 - o.discount_pct / 100.0), 2) as net_amount,
    round(i.gross_amount * (1 - o.discount_pct / 100.0) * fx.usd_rate, 2) as net_amount_usd
from read_csv_auto('{src}/orders.csv') o
join items i using (order_id)
join read_csv_auto('{src}/fx_rates.csv') fx using (currency)
"""

# Each defect is a realistic bug a tester should catch.
DEFECTS = {
    "dropped_rows": "delete from fact_order where order_id % 97 = 0",
    "duplicate_rows": "insert into fact_order select * from fact_order where order_id % 211 = 0",
    "wrong_rounding": "update fact_order set net_amount_usd = floor(net_amount_usd) where order_id % 13 = 0",
    "orphan_customer": "update fact_order set customer_id = 99999 where order_id = 5",
    "email_not_lowered": "update dim_customer set email = upper(email) where customer_id % 50 = 0",
    "null_status": "update fact_order set order_status = null where order_id % 301 = 0",
}


def run(target: Path = DEFAULT_TARGET, defects: bool = False) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(target))
    con.execute(DIM_CUSTOMER.format(src=SRC.as_posix()))
    con.execute(FACT_ORDER.format(src=SRC.as_posix()))
    if defects:
        for sql in DEFECTS.values():
            con.execute(sql)
    con.close()
    return target


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--defects", action="store_true", help="inject known bugs to prove the tests catch them")
    p.add_argument("--target", default=str(DEFAULT_TARGET))
    a = p.parse_args()
    print("Loaded", run(Path(a.target), a.defects), "(with defects)" if a.defects else "")
