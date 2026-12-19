
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.database.db import SessionLocal
from app.database.models import Customer, Order


random.seed(42)

CUSTOMER_NAMES = [
    "Aarav Sharma", "Priya Patel", "Rahul Kumar",
    "Ananya Rao", "Vikram Singh", "Sneha Joshi",
    "Arjun Mehta", "Kavya Reddy", "Rohan Gupta",
    "Diya Nair", "Aditya Shah", "Isha Kulkarni",
    "Karan Verma", "Meera Desai", "Siddharth Jain",
    "Aditi Shetty", "Nikhil Das", "Pooja Iyer",
    "Varun Rao", "Neha Kapoor"
]

PRODUCTS = [
    "Wireless Headphones",
    "Smart Watch",
    "Bluetooth Speaker",
    "Laptop Stand",
    "Mechanical Keyboard",
    "Wireless Mouse",
    "USB-C Hub",
    "Power Bank",
    "Webcam",
    "Monitor"
]

STATUSES = ["delivered", "shipped", "processing", "cancelled"]


def seed_database():
    db = SessionLocal()

    try:
        # Prevent duplicate data if the script is run again.
        if db.query(Customer).first():
            print("Sample data already exists. No new data inserted.")
            return

        customers = []

        # Create 50 customers.
        for i in range(50):
            name = CUSTOMER_NAMES[i % len(CUSTOMER_NAMES)]
            customer = Customer(
                name=f"{name} {i + 1}",
                email=f"customer{i + 1}@example.com"
            )
            customers.append(customer)

        db.add_all(customers)
        db.flush()

        # Create 2 orders for every customer.
        orders = []

        for customer in customers:
            for _ in range(2):
                status = random.choices(
                    STATUSES,
                    weights=[60, 15, 15, 10],
                    k=1
                )[0]

                created_at = datetime.now(timezone.utc) - timedelta(
                    days=random.randint(1, 90)
                )

                delivered_at = None

                if status == "delivered":
                    delivered_at = created_at + timedelta(
                        days=random.randint(2, 7)
                    )

                order = Order(
                    customer_id=customer.customer_id,
                    product=random.choice(PRODUCTS),
                    amount=Decimal(
                        str(random.randint(500, 15000))
                    ),
                    status=status,
                    created_at=created_at,
                    delivered_at=delivered_at
                )

                orders.append(order)

        db.add_all(orders)
        db.commit()

        print("Resolvia AI sample data inserted successfully!")
        print(f"Customers created: {db.query(Customer).count()}")
        print(f"Orders created: {db.query(Order).count()}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
