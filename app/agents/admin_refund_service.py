
from app.database.db import SessionLocal
from app.database.models import Refund, Order, Customer


def get_refund_requests(status="pending_approval"):
    """
    Retrieve refund requests with customer and order details.
    """

    db = SessionLocal()

    try:
        refunds = (
            db.query(Refund, Order, Customer)
            .join(Order, Refund.order_id == Order.order_id)
            .join(Customer, Order.customer_id == Customer.customer_id)
            .filter(Refund.status == status)
            .order_by(Refund.created_at.desc())
            .all()
        )

        results = []

        for refund, order, customer in refunds:
            results.append({
                "refund_id": refund.refund_id,
                "order_id": order.order_id,
                "customer_id": customer.customer_id,
                "customer_name": customer.name,
                "customer_email": customer.email,
                "product": order.product,
                "order_amount": float(order.amount),
                "refund_amount": float(refund.amount),
                "order_status": order.status,
                "refund_status": refund.status,
                "created_at": refund.created_at.isoformat()
            })

        return results

    finally:
        db.close()


from app.agents.refund_approval import process_refund_decision


def review_refund(refund_id: int, decision: str):
    """
    Process an administrator's refund decision.
    """

    if decision not in ["approve", "reject"]:
        return {
            "success": False,
            "message": "Invalid decision."
        }

    try:
        result = process_refund_decision(
            refund_id=refund_id,
            decision=decision,
            reviewer="admin_dashboard"
        )

        return result

    except Exception as error:
        return {
            "success": False,
            "message": str(error)
        }
