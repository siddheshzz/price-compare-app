"""Central configuration. One place reads the environment; everything else
receives a Settings object (composition root: api.dependencies / main.py).

No infra/framework imports here beyond stdlib — config is depended on by
every layer, so it must depend on nothing.
"""

import os
from dataclasses import dataclass
from functools import lru_cache

# No password baked in: set DATABASE_URL (with credentials) in your environment / .env.
DEFAULT_DATABASE_URL = "postgresql+psycopg://pricecompare@localhost:5432/pricecompare"
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


@dataclass(frozen=True)
class Settings:
    database_url: str
    cors_origins: tuple = ("http://localhost:5173",)
    http_timeout_s: float = 25.0
    http_delay_s: float = 1.0  # minimum polite delay between retailer requests
    user_agent: str = DEFAULT_USER_AGENT
    refresh_hours: float = 6.0
    refresh_max_listings: int = 0  # 0 = all enabled listings (worker default)
    worker_run_on_start: bool = True
    # Admin API (add products, review listings). Empty = admin API disabled.
    admin_key: str = ""
    # Discovery: skip browser (Playwright) adapters, e.g. on a 512 MB web
    # instance; cap product pages fetched per store per search.
    discovery_skip_browser: bool = False
    discovery_max_products: int = 12
    # User "add this phone" requests: distinct people needed before auto-adding,
    # and how long a request counts. Salt for hashing client IPs.
    request_threshold: int = 3
    request_window_days: int = 30
    request_salt: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        database_url = os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
        # Normalise bare postgres URLs to the psycopg dialect SQLAlchemy expects.
        for bare in ("postgresql://", "postgres://"):
            if database_url.startswith(bare):
                database_url = "postgresql+psycopg://" + database_url[len(bare) :]
                break
        return cls(
            database_url=database_url,
            cors_origins=tuple(
                o.strip()
                for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",")
                if o.strip()
            ),
            http_delay_s=float(os.environ.get("RETAILER_DELAY_S", "1.0")),
            http_timeout_s=float(os.environ.get("RETAILER_TIMEOUT_S", "25")),
            refresh_hours=float(os.environ.get("PRICE_REFRESH_HOURS", "6")),
            refresh_max_listings=int(os.environ.get("REFRESH_MAX_LISTINGS", "0")),
            worker_run_on_start=os.environ.get("WORKER_RUN_ON_START", "1") != "0",
            admin_key=os.environ.get("ADMIN_KEY", "").strip(),
            discovery_skip_browser=os.environ.get("DISCOVERY_SKIP_BROWSER", "0") == "1",
            discovery_max_products=int(os.environ.get("DISCOVERY_MAX_PRODUCTS", "12")),
            request_threshold=max(1, int(os.environ.get("REQUEST_THRESHOLD", "3"))),
            request_window_days=int(os.environ.get("REQUEST_WINDOW_DAYS", "30")),
            request_salt=os.environ.get("REQUEST_SALT", "").strip()
            or os.environ.get("ADMIN_KEY", "").strip(),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
