"""Central configuration. One place reads the environment; everything else
receives a Settings object (composition root: api.dependencies / main.py).

No infra/framework imports here beyond stdlib — config is depended on by
every layer, so it must depend on nothing.
"""

import os
from dataclasses import dataclass
from functools import lru_cache

DEFAULT_DATABASE_URL = "postgresql+psycopg://pricecompare:<set-in-local-env>@localhost:5432/pricecompare"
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
    scheduler_enabled: bool = False
    refresh_hours: float = 6.0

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
            scheduler_enabled=os.environ.get("ENABLE_SCHEDULER") == "1",
            refresh_hours=float(os.environ.get("PRICE_REFRESH_HOURS", "6")),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
