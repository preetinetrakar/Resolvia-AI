
from decimal import Decimal

from app.database.db import SessionLocal
from app.database.models import Customer, Order, Refund, AuditLog
from app.agents.refund_rules import check_refund_eligibility


def create_refund_request(
    customer_id: int,
    order_id: int,
    requested_amount=None
):
    """
    Create a refund request after validating customer ownership
    and refund eligibility.

    This function does not issue money or approve refunds.
    """

    db = SessionLocal()

    try:
        # Verify customer exists.
        customer = db.query(Customer).filter(
            Customer.customer_id == customer_id
        ).first()

        if customer is None:
            return {
                "success": False,
                "message": "Customer not found."
            }

        # Verify order exists and belongs to this customer.
        order = db.query(Order).filter(
            Order.order_id == order_id,
            Order.customer_id == customer_id
        ).first()

        if order is None:
            return {
                "success": False,
                "message": "Order not found for this customer."
            }

        # Check eligibility.
        eligibility = check_refund_eligibility(
            order_id,
            requested_amount
        )

        if not eligibility["eligible"]:
            return {
                "success": False,
                "message": eligibility["reason"]
            }

        # Determine refund amount.
        amount = (
            Decimal(str(requested_amount))
            if requested_amount is not None
            else Decimal(str(order.amount))
        )

        # Create refund request.
        refund = Refund(
            order_id=order_id,
            amount=amount,
            status="pending_approval"
        )

        db.add(refund)
        db.flush()

        # Record audit event.
        audit = AuditLog(
            customer_id=customer_id,
            order_id=order_id,
            action="REFUND_REQUEST_CREATED",
            details=(
                f"Refund ID: {refund.refund_id}; "
                f"Amount: {amount}; "
                "Status: pending_approval"
            )
        )

        db.add(audit)
        db.commit()

        return {
            "success": True,
            "message": "Refund request created successfully.",
            "refund_id": refund.refund_id,
            "order_id": order_id,
            "amount": float(amount),
            "status": refund.status
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
