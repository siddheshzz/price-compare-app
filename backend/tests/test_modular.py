"""Architecture tests: layering rules that keep the codebase modular.

- domain layer must not import framework/infra libraries
- the adapter registry maps store names -> adapters implementing the port
  (constructing adapters must not touch the network)
"""
import os

from app.adapters.registry import build_registry
from app.config import Settings

APP_DIR = os.path.join(os.path.dirname(__file__), "..", "app")
FORBIDDEN_IN_DOMAIN = ("fastapi", "sqlalchemy", "httpx", "bs4", "uvicorn")


def test_domain_layer_is_pure():
    for root, _dirs, files in os.walk(os.path.join(APP_DIR, "domain")):
        for name in files:
            if name.endswith(".py"):
                src = open(os.path.join(root, name)).read()
                for lib in FORBIDDEN_IN_DOMAIN:
                    assert f"import {lib}" not in src and f"from {lib}" not in src, \
                        f"domain/{name} imports {lib}"


def test_ports_define_retailer_interface():
    src = open(os.path.join(APP_DIR, "ports", "retailers.py")).read()
    assert "class RetailerAdapter" in src and "def search" in src and "def fetch_product" in src


def test_registry_builds_all_adapters_without_network():
    registry = build_registry(Settings(database_url="sqlite:///:memory:"))
    assert set(registry) == {"Amazon.in", "Flipkart"}
    for name, adapter in registry.items():
        assert adapter.store_name == name
        assert callable(adapter.search) and callable(adapter.fetch_product)


def test_application_layer_has_no_concrete_retailer_imports():
    app_root = os.path.join(APP_DIR, "application")
    for name in os.listdir(app_root):
        if name.endswith(".py"):
            for line in open(os.path.join(app_root, name)):
                if line.startswith(("from ..adapters", "from .adapters", "import app.adapters")):
                    raise AssertionError(f"application/{name} imports concrete adapters: {line.strip()}")


def test_settings_defaults_are_anchored():
    s = Settings.from_env()
    assert s.database_url.startswith("sqlite:///")
    assert s.http_delay_s == 1.0 and s.scheduler_enabled is False
