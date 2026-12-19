
from app.database.operations import (
    get_customer_by_email,
    get_order_by_id,
    get_customer_orders,
)


def test_customer_lookup():
    customer = get_customer_by_email("customer1@example.com")
    assert customer is not None
    assert customer.email == "customer1@example.com"


def test_order_lookup():
    customer = get_customer_by_email("customer1@example.com")
    orders = get_customer_orders(customer.customer_id)

    assert len(orders) >= 2

    order = get_order_by_id(orders[0].order_id)
    assert order is not None
    assert order.customer_id == customer.customer_id


def test_customer_orders():
    customer = get_customer_by_email("customer1@example.com")
    orders = get_customer_orders(customer.customer_id)

    assert len(orders) >= 2
