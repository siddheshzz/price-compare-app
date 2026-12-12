"""Architecture tests: layering rules that keep the codebase modular.

- domain layer must not import framework/infra libraries
- the adapter registry maps store names -> adapters implementing the port
  (constructing adapters must not touch the network)
"""

import os
from pathlib import Path

from app.adapters.registry import build_registry
from app.config import Settings

APP_DIR = os.path.join(os.path.dirname(__file__), "..", "app")
FORBIDDEN_IN_DOMAIN = ("fastapi", "sqlalchemy", "httpx", "bs4", "uvicorn")


def test_domain_layer_is_pure():
    for root, _dirs, files in os.walk(os.path.join(APP_DIR, "domain")):
        for name in files:
            if name.endswith(".py"):
                src = Path(root, name).read_text()
                for lib in FORBIDDEN_IN_DOMAIN:
                    assert f"import {lib}" not in src and f"from {lib}" not in src, (
                        f"domain/{name} imports {lib}"
                    )


def test_ports_define_retailer_interface():
    src = Path(APP_DIR, "ports", "retailers.py").read_text()
    assert "class RetailerAdapter" in src and "def search" in src and "def fetch_product" in src


def test_registry_builds_all_adapters_without_network():
    from app.domain.constants import StoreName

    registry = build_registry(Settings(database_url="sqlite:///:memory:"))
    assert set(registry) == {
        StoreName.AMAZON_IN,
        StoreName.FLIPKART,
        StoreName.APPLE_INDIA,
        StoreName.GIRIAS,
        StoreName.VIJAY_SALES,
        StoreName.ONEPLUS_INDIA,
        StoreName.SANGEETHA_MOBILES,
        StoreName.POORVIKA,
        StoreName.TATA_CLIQ,
        StoreName.BAJAJ_ELECTRONICS,
        StoreName.SAMSUNG_INDIA,
    }
    for name, adapter in registry.items():
        assert adapter.store_name == name
        assert callable(adapter.search) and callable(adapter.fetch_product)


def test_application_layer_has_no_concrete_retailer_imports():
    app_root = os.path.join(APP_DIR, "application")
    for name in os.listdir(app_root):
        if name.endswith(".py"):
            for line in Path(app_root, name).read_text().splitlines():
                if line.startswith(("from ..adapters", "from .adapters", "import app.adapters")):
                    raise AssertionError(
                        f"application/{name} imports concrete adapters: {line.strip()}"
                    )


def test_no_magic_domain_strings_outside_constants():
    """Every status/source/store/brand/model value must come from
    domain.constants enums — quoted literals elsewhere fail this test."""
    from app.domain.constants import (
        AcquisitionMethod,
        Brand,
        CommunityStatus,
        Condition,
        Confidence,
        ConsensusOutcome,
        HealthStatus,
        Model,
        ReadingStatus,
        SourceType,
        StoreName,
    )

    forbidden = set()
    for enum in (
        ReadingStatus,
        CommunityStatus,
        SourceType,
        StoreName,
        Brand,
        Model,
        AcquisitionMethod,
        Condition,
        ConsensusOutcome,
        Confidence,
        HealthStatus,
    ):
        forbidden.update(m.value for m in enum)
    constants_path = os.path.join(APP_DIR, "domain", "constants.py")
    for root, _dirs, files in os.walk(APP_DIR):
        for name in files:
            if not name.endswith(".py"):
                continue
            path = os.path.join(root, name)
            if path == constants_path:
                continue
            # OpenAPI tags / route paths are presentation labels, not domain values.
            src = "\n".join(
                line for line in Path(path).read_text().splitlines() if "tags=" not in line
            )
            for value in forbidden:
                assert f'"{value}"' not in src and f"'{value}'" not in src, (
                    f"{os.path.relpath(path, APP_DIR)} hardcodes {value!r}; use domain.constants"
                )


def test_frontend_naming_conventions():
    """components/*.tsx PascalCase, hooks use*.ts, api/lib camelCase files."""
    import re

    frontend = os.path.join(APP_DIR, "..", "..", "frontend", "src")
    for name in os.listdir(os.path.join(frontend, "components")):
        assert re.fullmatch(r"[A-Z][A-Za-z0-9]*\.tsx", name), f"component {name}"
    for name in os.listdir(os.path.join(frontend, "hooks")):
        assert re.fullmatch(r"use[A-Z][A-Za-z0-9]*\.ts", name), f"hook {name}"
    for folder in ("api", "lib"):
        for name in os.listdir(os.path.join(frontend, folder)):
            assert re.fullmatch(r"[a-z][A-Za-z0-9]*\.ts", name), f"{folder}/{name}"


def test_settings_defaults_are_anchored(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    s = Settings.from_env()
    assert s.database_url.startswith("postgresql+psycopg://")
    assert s.http_delay_s == 1.0 and s.refresh_max_listings == 0 and s.worker_run_on_start is True


def test_settings_normalises_bare_postgres_urls(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@db:5432/app")
    assert Settings.from_env().database_url == "postgresql+psycopg://user:pass@db:5432/app"
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@db:5432/app")
    assert Settings.from_env().database_url == "postgresql+psycopg://user:pass@db:5432/app"
