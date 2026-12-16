"""Composition root. create_app() wires layers together:

config -> infrastructure (engine/seed) -> api routers (HTTP) -> application
services -> domain + ports -> adapters (registered retailers).

Consumers: `uvicorn app.main:app`. Tests use `create_app(settings=...)` or
the module-level `app`.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routers import (
    admin,
    automation,
    catalogue,
    community,
    discovery,
    health,
    prices,
    requests,
)
from .application.catalogue_service import seed_catalogue
from .config import Settings, get_settings
from .infrastructure.database import SessionLocal, init_db


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    init_db()
    db = SessionLocal()
    try:
        seed_catalogue(db)
    finally:
        db.close()

    app = FastAPI(title="Indian Smartphone Price Comparison — POC")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for module in (health, catalogue, prices, discovery, community, automation, admin, requests):
        app.include_router(module.router)

    # NOTE: periodic refreshing lives in the separate worker process
    # (python -m app.worker), never in the web process.
    return app


app = create_app()
