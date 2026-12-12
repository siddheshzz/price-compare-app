# Phone Prices — Indian Smartphone Price Comparison (POC)

A small local web app that collects smartphone prices from many Indian
shopping sites and shows them in one clean page, lowest first.

**You pick:** phone → storage → colour
**You see:** one row per shop (shop name + price). Clicking the shop name
opens that exact product page so you can verify the price yourself.
Below the table, a price-history chart lets you tick multiple shops and
compare how their prices moved over time.

At the time of writing, live automated prices are collected from
**Amazon.in, Flipkart, Apple India, Girias, Vijay Sales, OnePlus India,
Sangeetha Mobiles, Poorvika, Bajaj Electronics and Samsung India**
(plus Tata CLiQ's search API — it currently returns accessories for phone
queries). Croma and Reliance Digital block automated access and are
covered by community reports and a browser extension instead.

---

## How to run it

### Option A — Docker (recommended, everything included)

Prerequisite: Docker with the Compose plugin.

```bash
docker compose up --build
```

| Service | URL | What it is |
|---|---|---|
| Frontend | http://localhost:5173 | the price page (nginx, also proxies `/api` to the backend) |
| Backend | http://localhost:8000/docs | FastAPI with interactive API docs |
| Worker | *(no port)* | background refresh process — see “How prices stay fresh” |
| PostgreSQL | `localhost:5433` | database (`pricecompare` / `pricecompare` / `pricecompare`, local defaults) |
| Adminer | http://localhost:8080 | database browser (System: PostgreSQL, prefilled) |
| Metabase | http://localhost:3000 | optional analytics UI; after first-run setup, add Postgres as a data source (host `postgres`, port 5432) |

- Data persists in the Docker volume `pg-data`.
- A **fresh** volume starts with the phone catalogue but no prices. Populate it with a discovery call, for example:
  ```bash
  curl -X POST "http://localhost:8000/discover/Apple%20India" \
    -H 'Content-Type: application/json' -d '{"query":"iPhone 18 Pro"}'
  ```
  …or migrate an existing SQLite file in:
  `DATABASE_URL=postgresql+psycopg://pricecompare:<set-in-local-env>@localhost:5433/pricecompare python3 scripts/migrate_sqlite_to_postgres.py`
- Stop: `docker compose down` (keeps data) · reset everything including data: `docker compose down -v`.
- Useful logs: `docker compose logs -f worker` (watch prices being refreshed).

### Option B — Run locally without Docker

Prerequisites: Python 3.11+, Node 18+, and a reachable PostgreSQL
(easiest: `docker compose up -d postgres` just for the database, or any
Postgres you already have — set `DATABASE_URL` accordingly, see `.env.example`).

```bash
pip install -r backend/requirements.txt              # once
python3 -m playwright install chromium               # once — only needed for the Samsung India adapter
npm install --prefix frontend                        # once
```

Then run three processes in three terminals:

```bash
# terminal 1 — backend (creates tables + seeds catalogue on first start)
cd backend && uvicorn app.main:app --port 8000

# terminal 2 — background worker (keeps prices fresh)
cd backend && python3 -m app.worker

# terminal 3 — frontend
npm run dev --prefix frontend
```

Open http://localhost:5173.

### Configuration

Copy `.env.example` to `.env` (Docker) or export variables in your shell.
The important ones:

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://pricecompare:…@localhost:5432/pricecompare` | PostgreSQL connection (Docker Compose overrides host/port) |
| `POSTGRES_USER/PASSWORD/DB` | `pricecompare` | Used by the Compose Postgres/Adminer services |
| `PRICE_REFRESH_HOURS` | `6` | Worker interval between refresh passes |
| `REFRESH_MAX_LISTINGS` | `0` | `0` = refresh **all** listings; a number caps each pass |
| `WORKER_RUN_ON_START` | `1` | Run one refresh immediately when the worker starts |
| `RETAILER_DELAY_S` / `RETAILER_TIMEOUT_S` | `1.0` / `25` | Polite delay / timeout for shop requests |

### Quick checks

```bash
bash scripts/check.sh                  # full gate: lint + format + tests + frontend build
curl http://localhost:8000/health      # backend alive?
curl -X POST http://localhost:8000/automate/refresh-now   # manual refresh right now
```

---

## How it works (the whole flow in five steps)

> **Collect → Check → Store → Refresh → Show**

1. **Collect.** One small helper (“adapter”) per shop knows how to ask that
   shop for a price: reading its web page, calling the data service its own
   website uses, reading data embedded in the page, or — for Samsung India
   only — loading the page in a real headless browser (Playwright).
   Every helper returns answers in one common format:
   title, price, MRP, in-stock, seller, colour, product link, source, time.
2. **Check.** Before anything is saved, the price must pass validation:
   exact brand/model/storage/RAM/colour match (S25 ≠ S25 Ultra/FE/Edge;
   iPhone Pro ≠ Pro Max), new phones only (refurbished/display units
   rejected), accessories rejected (cases, films, cables), conditional
   bank/exchange/cashback offers excluded from the base price. Suspicious
   readings (price above MRP, sudden >15% jumps, extreme deviation from a
   reference price, missing seller) are *flagged* — stored for honesty but
   never shown as the confirmed lowest. Flagged/rejected readings sink
   below accepted ones.
3. **Store.** Accepted and flagged observations are appended as **readings**
   in PostgreSQL, linked to a **listing** (one shop’s product page for one
   variant). Readings are never edited afterwards — that history powers
   the price-history chart.
4. **Refresh.** A standalone **worker process** re-visits every saved
   product link on a timer (see below) and appends fresh readings, so
   prices don’t go stale.
5. **Show.** The page asks the backend for the latest reading per shop for
   the chosen variant (+ optional colour), sorted lowest first. Readings
   older than 12h are marked *stale*; older than 48h are hidden entirely.

### Collecting a price for the first time: “discovery”

`POST /discover/{store}` with a query such as `"Samsung Galaxy S25 256GB"`:

1. The shop’s adapter `search()` returns candidates.
2. Each candidate title is parsed and pre-checked against the catalogue —
   look-alikes are skipped *before* spending product-page requests.
3. Surviving candidates are confirmed on their product page/API record
   (max 8 fetches per run; multi-variant pages like Apple’s are fetched
   once and yield all variants). The confirmed version is preferred only
   when it is the same variant and actually has a price.
4. Each survivor goes through the same check-and-store funnel as refresh.

### Keeping prices fresh: the worker

The worker (`python -m app.worker`, Compose service `worker`) is a
**separate background process** — the web server never schedules anything.

- Starts its first refresh **immediately** (`WORKER_RUN_ON_START`), then
  repeats every `PRICE_REFRESH_HOURS` (default 6h), anchored to its start
  time. The schedule lives in memory: stopping Docker loses the countdown,
  and the next start simply refreshes immediately and re-anchors.
- Each pass: fresh DB session → for every enabled listing, fetch via its
  shop’s adapter → validate → append reading → update that shop’s health
  (`last_success_at` / `last_error`). Failures are isolated per listing.
- Run **only one worker** (see Limitations).

### Where each shop’s price comes from

| Shop | Method |
|---|---|
| Amazon.in, Flipkart, Girias, Bajaj Electronics | Server-rendered HTML (search cards + product pages) |
| Apple India | All 32 iPhone 18 Pro/Pro Max variants embedded as JSON on the buy page (`fetch_all`) |
| Poorvika | Server-rendered search page; product data inside `__NEXT_DATA__` |
| Vijay Sales, Sangeetha Mobiles, Tata CLiQ | The shop’s own search JSON API (callable directly) |
| OnePlus India | Storefront JSON API (`mallapi…/category/goods/fetch`), per-SKU price/stock |
| Samsung India | Browser-rendered pages via Playwright (its API blocks plain requests) |
| Croma, Reliance Digital | Block automated access (403 / Access Denied even in Chromium) → community reports + browser extension only |

Full per-shop evidence and the investigation method:
[`docs/VENDOR-RESEARCH.md`](docs/VENDOR-RESEARCH.md) ·
original feasibility snapshot: [`docs/FEASIBILITY.md`](docs/FEASIBILITY.md).

---

## Architecture

```text
Browser ──▶ Frontend (React/Vite or nginx) ──HTTP/JSON──▶ Backend API (FastAPI)
                                                            │ reads/writes
Worker (timer process) ──fetch──▶ Retailer adapters ──▶ PostgreSQL
        (same adapters)              │
Link clicking a store ───────────────┴──▶ retailer product page (new tab)
```

**Backend layers** (dependencies point inward; details in [`ARCHITECTURE.md`](ARCHITECTURE.md)):

| Layer | Path | Responsibility |
|---|---|---|
| Config | `backend/app/config.py` | All settings from environment in one place |
| Domain | `backend/app/domain/` | Pure rules: title parsing, price validation, consensus maths, central constants (no magic strings) |
| Ports | `backend/app/ports/` | The `RetailerAdapter` interface every shop helper implements |
| Adapters | `backend/app/adapters/` | One helper per shop + `HttpFetcher`/`BrowserFetcher` + `registry.py` (the only shop→code mapping) |
| Infrastructure | `backend/app/infrastructure/` | SQLAlchemy models, engine/session, repositories (all SQL in one place) |
| Application | `backend/app/application/` | `PriceService` (record/compare/colours/history), `DiscoveryService`, `RefreshService`, `CommunityService`, catalogue seeding |
| API | `backend/app/api/` | Thin routers per resource + DTO schemas; `main.create_app()` is the composition root |
| Worker | `backend/app/worker.py` | Standalone timer process that runs `RefreshService` periodically |

**Frontend modules:** `types`, `lib/` (formatting + mirrored constants),
`api/` (one module per resource), `hooks/` (`useCatalogue`, `useColours`,
`useCompare`, `useHistory`), `components/` (`PhoneSelector`,
`ComparisonTable`, `PriceHistory`), `App.tsx` (composition only).

### Database (PostgreSQL)

```text
products (1) ──< variants (many)            e.g. Galaxy S25 → 128/256/512GB
variants (1) ──< listings (many) >── (1) stores      listing = shop's page for a variant
listings (1) ──< readings (many, over time)          reading = one dated price observation
variants/stores (1) ──< community_submissions (many)
```

Key fields: `variants.storage_gb` (required; TB stored as 1024-multiples),
`variants.ram_gb/colour/reference_price` (nullable = unknown/unverified),
`stores.name` (unique), `stores.last_success_at/last_error` (adapter health),
`listings.product_url` (required — the click target), `readings.price/mrp/
in_stock/seller/colour/source/status/observed_at/reason`,
`community_submissions` (contributor + submitted time drive de-duplication
and 48h expiry). Full field-by-field notes are in
`backend/app/infrastructure/models.py`; schema is created by SQLAlchemy on
startup (`create_all` + a tiny colour-column autofix — there is no Alembic
in this POC). The test suite uses throwaway SQLite files for speed; runtime
is PostgreSQL.

### Main API endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | Liveness |
| `GET /catalogue` | Products + variants for the dropdowns |
| `GET /stores` | Shop health (method, last success/error) |
| `GET /compare?variant_id=&colour=` | Latest price per store, lowest valid first |
| `GET /compare/colours?variant_id=` | Colours observed for a variant |
| `GET /history?variant_id=&colour=&days=90` | Per-listing price series for charts |
| `POST /readings` | Record one observation (extension/scripts/manual) |
| `POST /discover/{store}` | Find & save listings for a query (also legacy `/discover/amazon`, `/discover/flipkart`) |
| `POST /automate/refresh-now?max_listings=` | Manual refresh pass |
| `POST/GET /community/*` | Community submissions + consensus calculation |

Interactive docs: http://localhost:8000/docs

---

## Project structure

```text
backend/      FastAPI app (app/: config, domain, ports, adapters, infrastructure,
              application, api, worker) + tests with saved real-response fixtures
frontend/     React + Vite + TypeScript (dist served by nginx in Docker)
extension/    Optional Chrome extension: sends the product page you're viewing
              to the local backend (source=browser) — the human route for
              shops that block servers
docs/         Feasibility report, vendor research, browser-spike findings
scripts/      check.sh (full quality gate), runnable discovery helper,
              SQLite→Postgres migration, feasibility probes
docker-compose.yml, ARCHITECTURE.md, AGENT.md (original brief)
```

## Testing & standards

```bash
bash scripts/check.sh     # Ruff lint+format, pytest, ESLint, frontend build — must pass
```

- Parser tests run against **saved real responses** captured from the live
  sites (labelled as such — never presented as live-tested), plus synthetic
  HTML tests labelled mock-only, and architecture tests that enforce layering,
  naming conventions, and “no magic strings outside `domain/constants.py`”.
- Coding standards: Ruff (line length 100), ESLint + `tsc --strict`,
  `.editorconfig`, GitHub Actions CI (`.github/workflows/ci.yml`).
- Ethics by design: no paid APIs, no proxies, no CAPTCHA/anti-bot bypass,
  robots.txt-disallowed paths are not used, retailers are fetched politely
  (1s delay) and blocked shops are reported honestly.

Revert point before the colour/history/Docker work: git tag **`v1-working`**.

---

## Limitations (honest list)

- **Retailers change.** Pages and APIs move; an adapter can break until
  updated. Failures are isolated per shop and visible via `/stores`.
- **One worker only.** The worker has no distributed lock — running two
  workers duplicates work and readings. (A Postgres advisory lock or
  per-listing claiming would be the fix; see Future scope.)
- **Refresh is sequential.** All listings are checked one-by-one with
  polite delays; a full pass over ~300 listings takes minutes. Fine at
  this scale, slow at 10×.
- **Samsung India** only prices its base storage online (its shop API
  returns no price for other SKUs) — other variants come from other shops.
- **Girias prices are volatile** between fetches and are flagged when
  inconsistent (e.g. price above MRP).
- **Tata CLiQ** currently returns accessories for phone queries; **Croma**
  and **Reliance Digital** block automated access entirely.
- **No DB unique constraint** on `(variant, store, URL)` (uniqueness is
  application-level) and **no secondary indexes** yet — fine at POC scale.
- **No authentication or rate limiting** on the API; it is a local tool.
  Default Postgres credentials in Compose are for local development only.
- **Metabase image is tagged `latest`** in Compose — pin it for production.
- Schema changes are handled by `create_all` + a tiny autofix, not
  versioned migrations (no Alembic).

## Future enhancements

1. **Worker safety at scale:** Postgres advisory lock (quick) → per-listing
   `FOR UPDATE SKIP LOCKED` claiming; unique index on listings; indexes on
   `readings(listing_id, observed_at)`.
2. **Proper migrations** (Alembic) and a **persistent scheduler job store**
   if exact cross-restart 6-hour anchoring is ever required.
3. **Resilience:** per-retailer rate-limit queues with backoff/jitter,
   retry policies, and alerting when a store’s `last_error` persists
   (adapter drift detection using the saved-response fixtures).
4. **More retailers** using the same spike method (watch the site’s own
   network traffic in a browser → parser → fixture tests → register
   adapter), e.g. remaining regional chains; revive accessories-only
   sources if their catalogues change.
5. **Price intelligence:** drop alerts, price-change notifications,
   PIN-code-aware availability/pricing, “expected price” reference data
   per variant (enables stronger anomaly flagging).
6. **Productisation:** auth + rate limiting on the API, pinned image
   versions, secrets management, structured metrics/logging, and a
   queue-based worker (e.g. Celery/RQ) if refresh volume grows.
7. **UI polish:** store-status page return, richer history (per-colour
   overlays), shareable comparison links.

---

Built incrementally, one milestone per commit (M0 feasibility → M7 browser
extension, then colour/history, Docker, worker separation, PostgreSQL).
See [`AGENT.md`](AGENT.md) for the original brief and
[`ARCHITECTURE.md`](ARCHITECTURE.md) for layer-by-layer detail.
