import os
import sys
import tempfile

# File-backed (not :memory:) so the API's own sessions/threads share one DB.
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(
    tempfile.gettempdir(), "price_compare_test.db"
)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from app import models
from app.catalogue import seed_catalogue
from app.database import SessionLocal, engine


@pytest.fixture()
def db():
    models.Base.metadata.drop_all(bind=engine)
    models.Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    seed_catalogue(session)
    yield session
    session.close()
