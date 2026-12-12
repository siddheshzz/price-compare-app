"""One-off data migration: copy an existing SQLite database into PostgreSQL.

Usage:
  pip install -r backend/requirements.txt   # provides sqlalchemy + psycopg
  DATABASE_URL=postgresql+psycopg://pricecompare:<set-in-local-env>@localhost:5432/pricecompare \
      python3 scripts/migrate_sqlite_to_postgres.py --source backend/price_compare.db

Copies every table in FK-dependency order, preserves ids, then resets the
Postgres identity sequences so future inserts continue after the max id.
The target database must be empty (tables are created if missing).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from sqlalchemy import create_engine, inspect, select, text  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.infrastructure.models import Base  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="backend/price_compare.db", help="SQLite file to copy from")
    args = parser.parse_args()

    source_url = f"sqlite:///{os.path.abspath(args.source)}"
    target_url = get_settings().database_url
    if not target_url.startswith("postgresql"):
        parser.error(f"target DATABASE_URL must be PostgreSQL, got: {target_url}")

    source = create_engine(source_url)
    target = create_engine(target_url)
    Base.metadata.create_all(bind=target)

    with source.connect() as src, target.begin() as dst:
        for table in Base.metadata.sorted_tables:
            rows = [dict(r) for r in src.execute(select(table)).mappings()]
            if rows:
                dst.execute(table.insert(), rows)
            print(f"{table.name}: {len(rows)} rows")
            if "id" in table.columns and target.dialect.name == "postgresql":
                dst.execute(
                    text(
                        f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), "
                        f"COALESCE((SELECT MAX(id) FROM {table.name}), 1), true)"
                    )
                )
    print(f"Done. Target: {target_url.split('@')[-1]}")


if __name__ == "__main__":
    main()
