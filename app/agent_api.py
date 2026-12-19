
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import get_current_user
from app.database.operations import get_customer_by_email
from app.agents.workflow import run_resolvia

router = APIRouter(prefix="/agent", tags=["AI Agent"])


class AgentChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    order_id: int | None = Field(default=None, gt=0)
    requested_amount: float | None = Field(default=None, gt=0)


@router.post("/chat")
def agent_chat(
    data: AgentChatInput,
    current_user=Depends(get_current_user)
):
    if current_user["role"] != "customer":
        raise HTTPException(
            status_code=403,
            detail="Customer access only."
        )

    customer = get_customer_by_email(current_user["email"])

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer profile not found."
        )

    if data.order_id is not None:
        from app.database.db import SessionLocal
        from app.database.models import Order

        db = SessionLocal()
        try:
            order = db.query(Order).filter(
                Order.order_id == data.order_id,
                Order.customer_id == customer.customer_id
            ).first()

            if order is None:
                raise HTTPException(
                    status_code=404,
                    detail="Order not found."
                )
        finally:
            db.close()

    try:
        result = run_resolvia(
            message=data.message,
            customer_id=customer.customer_id,
            order_id=data.order_id,
            requested_amount=data.requested_amount
        )

        return {
            "success": True,
            "response": result.get("result")
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Agent workflow failed."
        )
