
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

# Project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Ensure data directory exists
(PROJECT_ROOT / "data").mkdir(parents=True, exist_ok=True)

# Database connection
database_url = settings.database_url

if database_url.startswith("sqlite:///./"):
    relative_path = database_url.replace("sqlite:///./", "", 1)
    database_url = f"sqlite:///{PROJECT_ROOT / relative_path}"

engine = create_engine(
    database_url,
    connect_args={"check_same_thread": False}
    if database_url.startswith("sqlite")
    else {}
)

# Enable foreign key constraints in SQLite
if database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
