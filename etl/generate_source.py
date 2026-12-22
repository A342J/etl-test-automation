"""Generates the source-system extract (an online shop's OLTP tables) as CSV files.

The data is synthetic but deliberately messy, as real extracts are: mixed-case
emails, extra spaces, lower-case country codes, repeated customer versions,
amounts in several currencies and cancelled orders.
"""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "source_data"
COUNTRIES = ["in", "IN", "us", "GB", "de", "AE", "sg"]
CURRENCIES = {"in": "INR", "us": "USD", "gb": "GBP", "de": "EUR", "ae": "AED", "sg": "SGD"}
FIRST = ["Asha", "Ravi", "John", "Emma", "Lukas", "Sara", "Omar", "Wei", "Priya", "Arjun", "Mia", "Noah"]
LAST = ["Rao", "Kumar", "Smith", "Brown", "Muller", "Khan", "Tan", "Reddy", "Iyer", "Lee"]
STATUSES = ["PAID", "paid", "SHIPPED", "CANCELLED", "Delivered"]


def generate(n_customers: int = 200, n_orders: int = 1500, seed: int = 7) -> None:
    rng = random.Random(seed)
    OUT.mkdir(parents=True, exist_ok=True)
    start = datetime(2026, 1, 1)

    customers = []
    for cid in range(1, n_customers + 1):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        country = rng.choice(COUNTRIES)
        created = start + timedelta(days=rng.randint(0, 200))
        email = f"{first}.{last}{cid}@Example.com"
        customers.append([cid, f"  {first} ", f"{last}  ", email, country, created.isoformat(sep=' ')])
        if rng.random() < 0.1:  # a later update of the same customer (newer email)
            customers.append([cid, first, last, email.replace("Example", "mail"), country,
                              (created + timedelta(days=30)).isoformat(sep=' ')])

    with open(OUT / "customers.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "first_name", "last_name", "email", "country_code", "updated_at"])
        w.writerows(customers)

    orders, items = [], []
    item_id = 1
    for oid in range(1, n_orders + 1):
        cust = rng.choice(customers)
        country = cust[4].lower()
        order_ts = start + timedelta(days=rng.randint(0, 340), minutes=rng.randint(0, 1440))
        discount = rng.choice([0, 0, 0, 5, 10])
        orders.append([oid, cust[0], order_ts.isoformat(sep=' '), rng.choice(STATUSES),
                       CURRENCIES[country], discount])
        for _ in range(rng.randint(1, 4)):
            items.append([item_id, oid, f"SKU-{rng.randint(100, 160)}", rng.randint(1, 5),
                          round(rng.uniform(5, 250), 2)])
            item_id += 1

    with open(OUT / "orders.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "customer_id", "order_ts", "status", "currency", "discount_pct"])
        w.writerows(orders)
    with open(OUT / "order_items.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order_item_id", "order_id", "sku", "quantity", "unit_price"])
        w.writerows(items)
    with open(OUT / "fx_rates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["currency", "usd_rate"])
        w.writerows([["USD", 1.0], ["INR", 0.012], ["GBP", 1.27], ["EUR", 1.09], ["AED", 0.2723], ["SGD", 0.74]])
    print(f"Source written to {OUT}: {len(customers)} customer rows, {len(orders)} orders, {len(items)} items")


if __name__ == "__main__":
    generate()
