import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .models import Base

# Anchored to backend/ so the DB is the same regardless of the cwd
# the server/script happens to be launched from.
_default_db = Path(__file__).resolve().parent.parent / "price_compare.db"
DB_URL = os.environ.get("DATABASE_URL", f"sqlite:///{_default_db}")
engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
