
from app.database.db import SessionLocal
from app.database.models import Refund, AuditLog


def process_refund_decision(
    refund_id: int,
    decision: str,
    reviewer: str = "admin"
):
    """
    Approve or reject a pending refund request.
    Approval changes status to 'issued' in this simulation.
    """

    decision = decision.strip().lower()

    if decision not in ["approve", "reject"]:
        return {
            "success": False,
            "message": "Decision must be approve or reject."
        }

    db = SessionLocal()

    try:
        refund = db.query(Refund).filter(
            Refund.refund_id == refund_id
        ).with_for_update().first()

        if refund is None:
            return {
                "success": False,
                "message": "Refund request not found."
            }

        if refund.status != "pending_approval":
            return {
                "success": False,
                "message": f"Refund is already {refund.status}."
            }

        if decision == "approve":
            refund.status = "issued"
            action = "REFUND_APPROVED"
        else:
            refund.status = "rejected"
            action = "REFUND_REJECTED"

        audit = AuditLog(
            order_id=refund.order_id,
            action=action,
            details=(
                f"Refund ID: {refund_id}; "
                f"Reviewer: {reviewer}; "
                f"Decision: {decision}"
            )
        )

        db.add(audit)
        db.commit()

        return {
            "success": True,
            "refund_id": refund_id,
            "status": refund.status,
            "message": f"Refund successfully {decision}d."
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
