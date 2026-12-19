
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from app.agents.refund_rules import check_refund_eligibility
from app.database.db import SessionLocal
from app.database.models import Customer, Order


def create_fresh_delivered_order():
    """Create a new delivered order exclusively for testing."""

    db = SessionLocal()

    try:
        customer = db.query(Customer).first()

        assert customer is not None, "No customer found in database."

        order = Order(
            customer_id=customer.customer_id,
            product="Refund Test Product",
            amount=Decimal("1000.00"),
            status="delivered",
            created_at=datetime.now(timezone.utc) - timedelta(days=6),
            delivered_at=datetime.now(timezone.utc) - timedelta(days=5)
        )

        db.add(order)
        db.commit()
        db.refresh(order)

        return order.order_id

    finally:
        db.close()


def test_order_not_found():
    result = check_refund_eligibility(999999)

    assert result["eligible"] is False
    assert result["reason"] == "Order not found."


def test_eligible_order():
    order_id = create_fresh_delivered_order()

    result = check_refund_eligibility(order_id)

    print("Eligibility result:", result)

    assert result["eligible"] is True
    assert result["order_id"] == order_id


def test_invalid_refund_amount():
    order_id = create_fresh_delivered_order()

    result = check_refund_eligibility(
        order_id,
        requested_amount=0
    )

    assert result["eligible"] is False
    assert "greater than zero" in result["reason"]
