"""Transformation-rule tests (TC-10 to TC-18): every target value is recomputed
independently from the source and compared."""
from conftest import scalar

LATEST_CUSTOMER = """
    select * from (select *, row_number() over (partition by customer_id order by updated_at desc) rn
                   from src_customers) where rn = 1
"""


def test_tc10_names_trimmed_and_full_name(wh):
    """TC-10: names are trimmed; full_name = first + ' ' + last."""
    assert scalar(wh, f"""select count(*) from dim_customer d join ({LATEST_CUSTOMER}) s using (customer_id)
        where d.first_name <> trim(s.first_name) or d.last_name <> trim(s.last_name)
           or d.full_name <> trim(s.first_name) || ' ' || trim(s.last_name)""") == 0


def test_tc11_email_lower_case(wh):
    """TC-11: email is the lower-case email of the latest customer version."""
    assert scalar(wh, f"""select count(*) from dim_customer d join ({LATEST_CUSTOMER}) s using (customer_id)
        where d.email <> lower(s.email)""") == 0


def test_tc12_country_code_upper(wh):
    """TC-12: country code is a 2-letter upper-case code."""
    assert scalar(wh, """select count(*) from dim_customer
        where country_code <> upper(country_code) or length(country_code) <> 2""") == 0


def test_tc13_latest_version_loaded(wh):
    """TC-13: valid_from equals the latest updated_at in the source."""
    assert scalar(wh, """select count(*) from dim_customer d
        join (select customer_id, max(cast(updated_at as timestamp)) mx from src_customers group by 1) s
        using (customer_id) where d.valid_from <> s.mx""") == 0


def test_tc14_status_mapping(wh):
    """TC-14: status mapping follows the rule in the mapping document."""
    assert scalar(wh, """select count(*) from fact_order f join src_orders o using (order_id)
        where f.order_status <> case when upper(o.status) in ('PAID','SHIPPED','DELIVERED','CANCELLED')
                                     then upper(o.status) else 'UNKNOWN' end""") == 0


def test_tc15_cancelled_flag(wh):
    """TC-15: is_cancelled is true exactly when the status is CANCELLED."""
    assert scalar(wh, """select count(*) from fact_order
        where is_cancelled <> (order_status = 'CANCELLED')""") == 0


def test_tc16_item_count(wh):
    """TC-16: item_count equals the number of source order lines."""
    assert scalar(wh, """select count(*) from fact_order f
        join (select order_id, count(*) n from src_order_items group by 1) i using (order_id)
        where f.item_count <> i.n""") == 0


def test_tc17_gross_and_net_amounts(wh):
    """TC-17: gross = sum(qty * price); net = gross * (1 - discount%); both rounded to 2 dp."""
    assert scalar(wh, """select count(*) from fact_order f
        join (select order_id, sum(quantity * unit_price) g from src_order_items group by 1) i using (order_id)
        join src_orders o using (order_id)
        where abs(f.gross_amount - round(i.g, 2)) > 0.005
           or abs(f.net_amount - round(i.g * (1 - o.discount_pct / 100.0), 2)) > 0.005""") == 0


def test_tc18_usd_conversion(wh):
    """TC-18: net_amount_usd = net_amount * USD rate of the order currency."""
    assert scalar(wh, """select count(*) from fact_order f join src_fx_rates x using (currency)
        where abs(f.net_amount_usd - round(f.net_amount * x.usd_rate, 2)) > 0.011""") == 0
