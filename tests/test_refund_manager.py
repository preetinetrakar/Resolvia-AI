
from app.agents.refund_manager import create_refund_request
from app.database.db import SessionLocal
from app.database.models import Customer, Order, Refund, AuditLog


def test_invalid_customer():
    result = create_refund_request(
        customer_id=999999,
        order_id=1
    )

    assert result["success"] is False
    assert result["message"] == "Customer not found."


def test_order_does_not_belong_to_customer():
    db = SessionLocal()

    try:
        customers = db.query(Customer).limit(2).all()
        orders = db.query(Order).all()

        if len(customers) < 2 or not orders:
            return

        order = next(
            (o for o in orders if o.customer_id == customers[0].customer_id),
            None
        )

        if order is None:
            return

        result = create_refund_request(
            customer_id=customers[1].customer_id,
            order_id=order.order_id
        )

        assert result["success"] is False
        assert "not found" in result["message"].lower()

    finally:
        db.close()


def test_refund_creation_and_audit_log():
    db = SessionLocal()

    try:
        # Find a recent delivered order without an existing refund.
        orders = db.query(Order).filter(
            Order.status == "delivered"
        ).all()

        eligible_order = None

        for order in orders:
            existing = db.query(Refund).filter(
                Refund.order_id == order.order_id
            ).first()

            if existing is None and order.delivered_at is not None:
                eligible_order = order
                break

        if eligible_order is None:
            return

        from datetime import datetime, timezone, timedelta

        eligible_order.delivered_at = (
            datetime.now(timezone.utc) - timedelta(days=5)
        )
        db.commit()

        customer_id = eligible_order.customer_id
        order_id = eligible_order.order_id

    finally:
        db.close()

    result = create_refund_request(
        customer_id=customer_id,
        order_id=order_id
    )

    assert result["success"] is True
    assert result["status"] == "pending_approval"

    db = SessionLocal()

    try:
        refund = db.query(Refund).filter(
            Refund.refund_id == result["refund_id"]
        ).first()

        assert refund is not None
        assert refund.status == "pending_approval"

        audit = db.query(AuditLog).filter(
            AuditLog.order_id == order_id,
            AuditLog.action == "REFUND_REQUEST_CREATED"
        ).first()

        assert audit is not None

    finally:
        db.close()
