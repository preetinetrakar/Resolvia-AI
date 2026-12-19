
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class RefundRequestInput(BaseModel):
    order_id: int = Field(gt=0)

    requested_amount: Decimal | None = Field(
        default=None,
        gt=0
    )


class RefundDecisionInput(BaseModel):
    refund_id: int = Field(gt=0)

    decision: Literal["approve", "reject"]
