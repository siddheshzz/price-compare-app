"""Live Amazon discovery run (M2). Usage:
  python3 scripts/run_amazon_live.py [query]
Records real readings into the local SQLite DB and prints a summary.
If Amazon blocks us, it prints 'blocked' — we stop, we do not bypass.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
# DATABASE_URL defaults to backend/price_compare.db (see app/database.py)

from app.catalogue import seed_catalogue
from app.database import SessionLocal, init_db
from app.discovery import discover_amazon

if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    seed_catalogue(db)
    query = sys.argv[1] if len(sys.argv) > 1 else "Samsung Galaxy S25 256GB"
    print(discover_amazon(db, query))
    db.close()
