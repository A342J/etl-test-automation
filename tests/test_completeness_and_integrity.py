"""Completeness, uniqueness and integrity tests (TC-01 to TC-08)."""
from conftest import scalar


def test_tc01_customer_count_matches_source(wh):
    """TC-01: one target row per distinct source customer."""
    assert scalar(wh, "select count(*) from dim_customer") == \
        scalar(wh, "select count(distinct customer_id) from src_customers")


def test_tc02_order_count_matches_source(wh):
    """TC-02: every source order is loaded."""
    assert scalar(wh, "select count(*) from fact_order") == scalar(wh, "select count(*) from src_orders")


def test_tc03_customer_key_unique(wh):
    """TC-03: no duplicate customer keys."""
    assert scalar(wh, """select count(*) from (select customer_id from dim_customer
                         group by 1 having count(*) > 1)""") == 0


def test_tc04_order_key_unique(wh):
    """TC-04: no duplicate order keys."""
    assert scalar(wh, """select count(*) from (select order_id from fact_order
                         group by 1 having count(*) > 1)""") == 0


def test_tc05_mandatory_keys_not_null(wh):
    """TC-05: keys are never null."""
    assert scalar(wh, "select count(*) from dim_customer where customer_id is null") == 0
    assert scalar(wh, "select count(*) from fact_order where order_id is null or customer_id is null") == 0


def test_tc06_no_missing_or_extra_orders(wh):
    """TC-06: source minus target and target minus source are both empty."""
    missing = scalar(wh, "select count(*) from (select order_id from src_orders except select order_id from fact_order)")
    extra = scalar(wh, "select count(*) from (select order_id from fact_order except select order_id from src_orders)")
    assert (missing, extra) == (0, 0)


def test_tc07_referential_integrity(wh):
    """TC-07: every order points to an existing customer."""
    assert scalar(wh, """select count(*) from fact_order f
                         left join dim_customer d using (customer_id) where d.customer_id is null""") == 0


def test_tc08_status_domain(wh):
    """TC-08: status is never null and only takes allowed values."""
    assert scalar(wh, """select count(*) from fact_order where order_status is null
                         or order_status not in ('PAID','SHIPPED','DELIVERED','CANCELLED','UNKNOWN')""") == 0
