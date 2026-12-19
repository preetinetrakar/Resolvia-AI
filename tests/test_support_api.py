
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database.db import SessionLocal
from app.database.models import User
from app.agents.user_service import create_user
from app.agents.auth_service import create_access_token


client = TestClient(app)

TEST_EMAIL = "customer1@example.com"
TEST_PASSWORD = "TestCustomerPass123!"


@pytest.fixture(scope="module")
def customer_token():
    create_user(
        email=TEST_EMAIL,
        password=TEST_PASSWORD,
        role="customer"
    )

    db = SessionLocal()

    try:
        user = db.query(User).filter_by(
            email=TEST_EMAIL
        ).first()

        assert user is not None
        assert user.role == "customer"

        return create_access_token(
            user.user_id,
            user.role
        )

    finally:
        db.close()


@pytest.fixture(scope="module")
def admin_token():
    db = SessionLocal()

    try:
        user = db.query(User).filter_by(
            role="admin",
            is_active=True
        ).first()

        assert user is not None

        return create_access_token(
            user.user_id,
            user.role
        )

    finally:
        db.close()


def test_unauthenticated_customer_access():
    response = client.get(
        f"/customers/{TEST_EMAIL}"
    )

    assert response.status_code == 401


def test_find_existing_customer(customer_token):
    response = client.get(
        f"/customers/{TEST_EMAIL}",
        headers={"Authorization": f"Bearer {customer_token}"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["email"] == TEST_EMAIL
    assert "customer_id" in data
    assert "name" in data


def test_find_nonexistent_customer(admin_token):
    response = client.get(
        "/customers/unknown@example.com",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 404


def test_customer_cannot_access_another_customer(customer_token):
    response = client.get(
        "/customers/unknown@example.com",
        headers={"Authorization": f"Bearer {customer_token}"}
    )

    assert response.status_code == 403


def test_get_customer_orders(customer_token):
    customer_response = client.get(
        f"/customers/{TEST_EMAIL}",
        headers={"Authorization": f"Bearer {customer_token}"}
    )

    assert customer_response.status_code == 200

    customer_id = customer_response.json()["customer_id"]

    response = client.get(
        f"/customers/{customer_id}/orders",
        headers={"Authorization": f"Bearer {customer_token}"}
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)

    assert all(
        order["customer_id"] == customer_id
        for order in response.json()
    )


def test_customer_cannot_access_other_orders(customer_token):
    response = client.get(
        "/customers/999999/orders",
        headers={"Authorization": f"Bearer {customer_token}"}
    )

    assert response.status_code == 403


def test_refund_request_invalid_order(customer_token):
    response = client.post(
        "/refunds/request",
        json={"order_id": 999999},
        headers={"Authorization": f"Bearer {customer_token}"}
    )

    assert response.status_code == 400


def test_unauthenticated_refund_decision():
    response = client.post(
        "/refunds/decision",
        json={
            "refund_id": 1,
            "decision": "approve"
        }
    )

    assert response.status_code == 401


def test_customer_cannot_approve_refund(customer_token):
    response = client.post(
        "/refunds/decision",
        json={
            "refund_id": 1,
            "decision": "approve"
        },
        headers={"Authorization": f"Bearer {customer_token}"}
    )

    assert response.status_code == 403
