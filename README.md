# Indian Smartphone Price Comparison — POC

Mini "Skyscanner for smartphones" POC. See `AGENT.md` for the brief,
`docs/FEASIBILITY.md` for the Milestone 0 investigation (what actually works),
`docs/VENDOR-RESEARCH.md` for the wider retailer research, and
`ARCHITECTURE.md` for the modular production-grade layout
(domain / ports / adapters / application / infrastructure / api; frontend
api+hooks+components) and enforced coding standards (no magic strings —
central `constants` enums both sides; Ruff + ESLint; `bash scripts/check.sh`).
**Clicking a store name in the comparison table opens that exact retailer
listing** so you can verify the price yourself.

Automated live sources today: **Amazon.in, Flipkart, Apple India, Girias,
Vijay Sales, OnePlus India, Sangeetha Mobiles, Poorvika, Bajaj Electronics,
Samsung India** (browser-rendered) — plus Tata CLiQ's search API (returns
accessories for phone queries today). Girias prices are volatile and get
flagged when inconsistent. Croma and Reliance Digital remain
Consensus/extension-only: 403 + robots.txt, and Access Denied even in a
real Chromium (see `docs/VENDOR-RESEARCH.md` for the browser-spike method
used to unlock the others).

Built incrementally, one milestone per commit:

- [x] M0 Feasibility investigation — `docs/FEASIBILITY.md`
- [x] M1 Core backend (schema, catalogue, validation, pytest) — `backend/` (database: **PostgreSQL**; tests use throwaway SQLite files for speed)
- [x] M2 First real retailer (Amazon — see feasibility report) — live tested 2026-12-11: 16 candidates → 6 saved, 10 look-alikes skipped
- [x] M3 React comparison dashboard — filters, per-store lowest-valid table, source labels, stale flags, store-status page; build + live API check passed
- [x] M4 Additional retailers — Flipkart live tested (₹91,499 S25 256GB); Vijay Sales GraphQL observed, browser spike still needed (not tested); Croma/Reliance remain Consensus-only (403)
- [x] M5 Consensus Hybrid (community submissions) — form, dedupe, one-vote-per-contributor consensus/confidence/disputed/expiry; 7 tests + live API check with sample data
- [x] M6 Basic automation (store health, stale rules) — standalone **worker process** (`python -m app.worker`, Compose service `worker`) refreshes all enabled listings on a timer (one pass at startup, then every `PRICE_REFRESH_HOURS`); `POST /automate/refresh-now` for manual runs
- [x] M7 Optional browser extension — `extension/` (MV3; syntax-validated, not yet loaded in a real browser — see its README)

## Backend (M1+)

```bash
pip install -r backend/requirements.txt
bash scripts/check.sh                         # FULL GATE: ruff + pytest + eslint + build
python3 -m playwright install chromium        # only needed for the Samsung India browser adapter
python3 -m pytest backend/tests -q          # 53 tests (unit + saved-response + architecture)
cd backend && uvicorn app.main:app --reload --port 8000   # needs a reachable Postgres (DATABASE_URL, see .env.example) or: docker compose up -d postgres
# background worker (separate terminal): python3 -m app.worker   # refreshes all listings on a timer
# GET /health  GET /catalogue  GET /stores  POST /readings  GET /compare?variant_id=N
# POST /discover/amazon | /discover/flipkart   POST /automate/refresh-now   /community/*
npm install --prefix frontend && npm run dev --prefix frontend   # http://localhost:5173
python3 scripts/run_amazon_live.py                                # live Amazon discovery
```

See `ARCHITECTURE.md` for config env vars and how to add a retailer adapter
(new adapter + one registry line; no service/router/UI changes).

## Run with Docker (recommended)

Requires Docker with the Compose plugin. One command builds and starts
everything (frontend via nginx, which proxies `/api` to the backend):

```bash
docker compose up --build
```

| Service  | URL | Notes |
|---|---|---|
| Frontend | http://localhost:5173 | the clean price page |
| Backend  | http://localhost:8000/docs | FastAPI (interactive API docs) |
| Adminer  | http://localhost:8080 | DB admin: System **PostgreSQL**, prefilled server `postgres` + the `POSTGRES_*` credentials below |
| Metabase | http://localhost:3000 | Optional analytics UI; after first-run setup add a PostgreSQL data source (host `postgres`, port 5432) |
| Postgres | localhost:5433 | `pricecompare` / `pricecompare` / `pricecompare` (local dev defaults, see `.env.example`; host port 5433 avoids a local PostgreSQL on 5432) |

- Data lives in the named Docker volume `pg-data` (PostgreSQL). A fresh volume starts
  with the catalogue but **no prices** — populate with discovery calls, e.g.
  `curl -X POST "http://localhost:8000/discover/Apple%20India" -H 'Content-Type: application/json' -d '{"query":"iPhone 18 Pro"}'`
  (or migrate an existing SQLite file in:
  `DATABASE_URL=postgresql+psycopg://pricecompare:<set-in-local-env>@localhost:5433/pricecompare python3 scripts/migrate_sqlite_to_postgres.py`).
- Stop: `docker compose down` (keeps data) · reset everything incl. data: `docker compose down -v`.
- Tunables via `.env`: `PRICE_REFRESH_HOURS` (default `6`), `REFRESH_MAX_LISTINGS` (`0` = all), `WORKER_RUN_ON_START` (default `1`). The `worker` Compose service runs the timer; the web backend never schedules anything itself.

Revert point for the pre-Docker working version: git tag **`v1-working`**.

No paid APIs, no proxies,
no CAPTCHA/anti-bot bypass; robots.txt-disallowed paths are not used.
Real, saved-response, mock and untested states are always labelled honestly.
