"""Persistence infrastructure: engine/session built from Settings."""

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from ..config import get_settings
from .models import Base

settings = get_settings()
_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine)


def _add_missing_columns() -> None:
    """Tiny migration: add colour columns to pre-colour databases (works on SQLite + Postgres)."""
    inspector = inspect(engine)
    wanted = {"listings": "colour", "readings": "colour"}
    with engine.begin() as conn:
        for table, column in wanted.items():
            if table in inspector.get_table_names():
                existing = {c["name"] for c in inspector.get_columns(table)}
                if column not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} VARCHAR"))


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _add_missing_columns()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
