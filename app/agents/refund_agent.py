
from app.agents.refund_manager import create_refund_request


def process_refund_request(
    customer_id: int,
    order_id: int,
    requested_amount=None
):
    """
    Process a customer's refund request.

    The existing refund manager handles:
    - Customer validation
    - Order ownership verification
    - Refund eligibility
    - Database insertion
    - Audit logging
    """

    try:
        result = create_refund_request(
            customer_id=customer_id,
            order_id=order_id,
            requested_amount=requested_amount
        )

        if result["success"]:
            return {
                "success": True,
                "message": result["message"],
                "refund_id": result["refund_id"],
                "order_id": result["order_id"],
                "amount": result["amount"],
                "status": result["status"]
            }

        return {
            "success": False,
            "message": result["message"]
        }

    except Exception as error:
        return {
            "success": False,
            "message": "Unable to process the refund request.",
            "error": str(error)
        }
