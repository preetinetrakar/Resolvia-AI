
from app.database.db import SessionLocal
from app.database.models import Customer, Order, Refund


def get_customer_by_email(email: str):
    """Find a customer using their email address."""
    db = SessionLocal()
    try:
        return db.query(Customer).filter(
            Customer.email == email.strip().lower()
        ).first()
    finally:
        db.close()


def get_order_by_id(order_id: int):
    """Find an order using its ID."""
    db = SessionLocal()
    try:
        return db.query(Order).filter(
            Order.order_id == order_id
        ).first()
    finally:
        db.close()


def get_customer_orders(customer_id: int):
    """Retrieve all orders belonging to a customer."""
    db = SessionLocal()
    try:
        return db.query(Order).filter(
            Order.customer_id == customer_id
        ).order_by(Order.created_at.desc()).all()
    finally:
        db.close()


def get_customer_refunds(customer_id: int):
    """Retrieve refund records belonging to a customer."""
    db = SessionLocal()
    try:
        return (
            db.query(Refund)
            .join(Order, Refund.order_id == Order.order_id)
            .filter(Order.customer_id == customer_id)
            .all()
        )
    finally:
        db.close()
