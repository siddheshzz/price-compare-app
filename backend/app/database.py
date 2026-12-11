"""Back-compat shim -> app.infrastructure.database."""

from .infrastructure.database import SessionLocal, engine, get_db, init_db

__all__ = ["SessionLocal", "engine", "get_db", "init_db"]
