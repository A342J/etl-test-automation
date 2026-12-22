"""Aggregate reconciliation (TC-19): totals in the target must match totals computed from the source."""
from conftest import scalar

SOURCE_TOTAL_USD = """
select round(sum(i.g * (1 - o.discount_pct / 100.0) * x.usd_rate), 2)
from src_orders o
join (select order_id, sum(quantity * unit_price) g from src_order_items group by 1) i using (order_id)
join src_fx_rates x using (currency)
"""


def test_tc19_total_revenue_usd_reconciles(wh):
    """TC-19: sum of net_amount_usd matches the source within rounding tolerance (0.01 per order)."""
    target = scalar(wh, "select round(sum(net_amount_usd), 2) from fact_order")
    source = scalar(wh, SOURCE_TOTAL_USD)
    orders = scalar(wh, "select count(*) from src_orders")
    assert abs(target - source) <= 0.01 * orders, f"target {target} vs source {source}"


def test_tc19b_revenue_by_currency_reconciles(wh):
    """TC-19b: the same check, split by currency, so a mismatch points to where it is."""
    rows = wh.execute("""
        with t as (select currency, sum(net_amount) amt, count(*) n from fact_order group by 1),
             s as (select o.currency, sum(round(i.g * (1 - o.discount_pct / 100.0), 2)) amt
                   from src_orders o
                   join (select order_id, sum(quantity * unit_price) g from src_order_items group by 1) i
                   using (order_id) group by 1)
        select t.currency, t.amt, s.amt, t.n from t join s using (currency)""").fetchall()
    for currency, target, source, n in rows:
        assert abs(target - source) <= 0.01 * n, f"{currency}: target {target} vs source {source}"
