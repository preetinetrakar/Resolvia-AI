
from app.agents.refund_approval import process_refund_decision


def test_invalid_decision():
    result = process_refund_decision(
        refund_id=1,
        decision="cancel"
    )

    assert result["success"] is False


def test_nonexistent_refund():
    result = process_refund_decision(
        refund_id=999999,
        decision="approve"
    )

    assert result["success"] is False
    assert result["message"] == "Refund request not found."
