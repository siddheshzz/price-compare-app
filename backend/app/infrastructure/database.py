"""Persistence infrastructure: engine/session built from Settings."""

import logging

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from ..config import get_settings
from .models import Base

settings = get_settings()
_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine)
log = logging.getLogger("price_compare.db")


# Additive, idempotent migrations for databases created before a column or
# index existed (create_all never alters existing tables). Works on SQLite and
# PostgreSQL. A real project would use Alembic; this keeps the POC dependency-free.
_TIMESTAMP = "TIMESTAMP WITH TIME ZONE"
_WANTED_COLUMNS = {
    "products": [
        ("category", "VARCHAR"),
        ("source", "VARCHAR"),
        ("created_at", _TIMESTAMP),
        ("discovery_state", "VARCHAR"),
        ("discovery_note", "VARCHAR"),
        ("discovery_updated_at", _TIMESTAMP),
    ],
    "stores": [("website", "VARCHAR")],
    "variants": [("source", "VARCHAR")],
    "listings": [
        ("colour", "VARCHAR"),
        ("title", "VARCHAR"),
        ("match_status", "VARCHAR"),
        ("match_score", "INTEGER"),
        ("match_reasons", "VARCHAR"),
        ("last_checked_at", _TIMESTAMP),
    ],
    "readings": [("colour", "VARCHAR")],
}
_WANTED_INDEXES = [
    "CREATE INDEX IF NOT EXISTS ix_readings_listing_observed ON readings (listing_id, observed_at)",
    "CREATE INDEX IF NOT EXISTS ix_listings_variant ON listings (variant_id)",
    # Unique last: it fails if old duplicate listings exist; that is logged, not fatal.
    "CREATE UNIQUE INDEX IF NOT EXISTS uq_listings_variant_store_url "
    "ON listings (variant_id, store_id, product_url)",
]


def _add_missing_columns() -> None:
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as conn:
        for table, columns in _WANTED_COLUMNS.items():
            if table not in tables:
                continue
            existing = {c["name"] for c in inspector.get_columns(table)}
            for column, sql_type in columns:
                if column not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}"))
    for statement in _WANTED_INDEXES:
        try:
            with engine.begin() as conn:  # own transaction: one failure aborts only itself
                conn.execute(text(statement))
        except Exception as e:  # noqa: BLE001 - e.g. duplicate rows block a unique index
            log.warning("index migration skipped (%s): %s", statement.split(" ON ")[0], e)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _add_missing_columns()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
