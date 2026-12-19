
from sqlalchemy.exc import IntegrityError

from app.database.db import SessionLocal
from app.database.models import User
from app.agents.auth_service import hash_password, verify_password


def create_user(email: str, password: str, role: str = "customer"):
    email = email.strip().lower()

    if not email or "@" not in email:
        return {"success": False, "message": "Invalid email address."}

    if role not in ("admin", "customer"):
        return {"success": False, "message": "Invalid user role."}

    db = SessionLocal()

    try:
        existing = db.query(User).filter_by(email=email).first()

        if existing:
            return {"success": False, "message": "Email already registered."}

        user = User(
            email=email,
            password_hash=hash_password(password),
            role=role
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return {
            "success": True,
            "user_id": user.user_id,
            "email": user.email,
            "role": user.role
        }

    except IntegrityError:
        db.rollback()
        return {"success": False, "message": "Email already registered."}

    except ValueError as exc:
        db.rollback()
        return {"success": False, "message": str(exc)}

    finally:
        db.close()


def authenticate_user(email: str, password: str):
    email = email.strip().lower()
    db = SessionLocal()

    try:
        user = db.query(User).filter_by(email=email).first()

        if not user or not user.is_active:
            return None

        if not verify_password(password, user.password_hash):
            return None

        return {
            "user_id": user.user_id,
            "email": user.email,
            "role": user.role
        }

    finally:
        db.close()
