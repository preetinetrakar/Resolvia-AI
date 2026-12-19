
import secrets
from datetime import datetime, timedelta, timezone


# Temporary server-side confirmation storage.
# Later, we can move this into the database.
_pending_confirmations = {}

CONFIRMATION_EXPIRY_MINUTES = 5


def create_pending_confirmation(
    customer_id: int,
    order_id: int,
    requested_amount: float = None
):
    """Create a unique, short-lived refund confirmation."""

    confirmation_id = secrets.token_urlsafe(32)

    _pending_confirmations[confirmation_id] = {
        "customer_id": customer_id,
        "order_id": order_id,
        "requested_amount": requested_amount,
        "expires_at": (
            datetime.now(timezone.utc)
            + timedelta(minutes=CONFIRMATION_EXPIRY_MINUTES)
        )
    }

    return confirmation_id


def consume_pending_confirmation(confirmation_id: str):
    """Validate and consume a pending confirmation exactly once."""

    pending = _pending_confirmations.pop(
        confirmation_id,
        None
    )

    if pending is None:
        return None

    if datetime.now(timezone.utc) > pending["expires_at"]:
        return None

    return {
        "customer_id": pending["customer_id"],
        "order_id": pending["order_id"],
        "requested_amount": pending["requested_amount"]
    }
