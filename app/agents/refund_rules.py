
from datetime import datetime, timezone
from decimal import Decimal

from app.database.db import SessionLocal
from app.database.models import Order, Refund


REFUND_WINDOW_DAYS = 30


def check_refund_eligibility(order_id: int, requested_amount=None):

    db = SessionLocal()

    try:
        # 1. Find the order
        order = db.query(Order).filter(
            Order.order_id == order_id
        ).first()

        if order is None:
            return {
                "eligible": False,
                "reason": "Order not found."
            }

        # 2. Check delivery status
        if order.status != "delivered":
            return {
                "eligible": False,
                "reason": "Only delivered orders are eligible."
            }

        # 3. Check delivery date
        if order.delivered_at is None:
            return {
                "eligible": False,
                "reason": "Delivery date is unavailable."
            }

        now = datetime.now(timezone.utc)
        delivered_at = order.delivered_at

        if delivered_at.tzinfo is None:
            delivered_at = delivered_at.replace(
                tzinfo=timezone.utc
            )

        days_since_delivery = (now - delivered_at).days

        if days_since_delivery > REFUND_WINDOW_DAYS:
            return {
                "eligible": False,
                "reason": "Refund window of 30 days has expired."
            }

        # 4. Validate refund amount
        amount = (
            Decimal(str(requested_amount))
            if requested_amount is not None
            else Decimal(str(order.amount))
        )

        if amount <= 0:
            return {
                "eligible": False,
                "reason": "Refund amount must be greater than zero."
            }

        if amount > order.amount:
            return {
                "eligible": False,
                "reason": "Refund amount cannot exceed the order amount."
            }

        # 5. Check existing refund
        existing_refund = db.query(Refund).filter(
            Refund.order_id == order_id
        ).first()

        if existing_refund is not None:
            return {
                "eligible": False,
                "reason": (
                    f"Refund already exists with status: "
                    f"{existing_refund.status}."
                )
            }

        # 6. Return eligibility result
        return {
            "eligible": True,
            "reason": "Order meets the refund eligibility rules.",
            "order_id": order.order_id,
            "requested_amount": float(amount),
            "order_amount": float(order.amount),
            "days_since_delivery": days_since_delivery
        }

    finally:
        db.close()
