
from fastapi import APIRouter, HTTPException, Depends

from app.api_schemas import (
    RefundRequestInput,
    RefundDecisionInput
)

from app.database.operations import (
    get_customer_by_email,
    get_customer_orders
)

from app.agents.refund_manager import create_refund_request
from app.agents.refund_approval import process_refund_decision
from app.auth import get_current_user, require_admin


router = APIRouter()


@router.get("/customers/{email}")
def find_customer(
    email: str,
    current_user=Depends(get_current_user)
):
    if (
        current_user["role"] != "admin"
        and current_user["email"] != email.lower()
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot access another customer's information."
        )

    customer = get_customer_by_email(email)

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    return {
        "customer_id": customer.customer_id,
        "name": customer.name,
        "email": customer.email
    }


@router.get("/customers/{customer_id}/orders")
def customer_orders(
    customer_id: int,
    current_user=Depends(get_current_user)
):
    if current_user["role"] != "admin":
        customer = get_customer_by_email(
            current_user["email"]
        )

        if not customer or customer.customer_id != customer_id:
            raise HTTPException(
                status_code=403,
                detail="You cannot access another customer's orders."
            )

    orders = get_customer_orders(customer_id)

    return [
        {
            "order_id": order.order_id,
            "customer_id": order.customer_id,
            "product": order.product,
            "amount": float(order.amount),
            "status": order.status
        }
        for order in orders
    ]


@router.post("/refunds/request")
def submit_refund_request(
    data: RefundRequestInput,
    current_user=Depends(get_current_user)
):
    customer = get_customer_by_email(
        current_user["email"]
    )

    if not customer:
        raise HTTPException(
            status_code=403,
            detail="No customer account is linked to this login."
        )

    result = create_refund_request(
        customer_id=customer.customer_id,
        order_id=data.order_id,
        requested_amount=data.requested_amount
    )

    if not result.get("success"):
        raise HTTPException(
            status_code=400,
            detail=result.get("message", "Refund request failed.")
        )

    return result


@router.post("/refunds/decision")
def refund_decision(
    data: RefundDecisionInput,
    current_user=Depends(require_admin)
):
    result = process_refund_decision(
        refund_id=data.refund_id,
        decision=data.decision,
        reviewer=current_user["email"]
    )

    if not result.get("success"):
        raise HTTPException(
            status_code=400,
            detail=result.get("message", "Refund decision failed.")
        )

    return result
