# Phone Prices — Indian Smartphone Price Comparison (POC)

A small local web app that collects smartphone prices from many Indian
shopping sites and shows them in one clean page, lowest first.

**You pick:** phone → storage → colour
**You see:** one row per shop (shop name + price). Clicking the shop name
opens that exact product page so you can verify the price yourself.
Below the table, a price-history chart lets you tick multiple shops and
compare how their prices moved over time.


---

![alt text](image.png)

https://github.com/user-attachments/assets/9d8b986c-cf41-41a7-920e-3c0eb44a0595

![alt text](UI.png)

## How to run it

### Configuration

Copy `.env.example` to `.env` (Docker) or export variables in your shell.
The important ones:

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://<user>:<password>@<host>:5432/<db>` (set via `.env` / environment) | PostgreSQL connection (Docker Compose overrides host/port) |
| `POSTGRES_USER/PASSWORD/DB` | from your local `.env` | Used by the Compose Postgres/Adminer services |
| `PRICE_REFRESH_HOURS` | `6` | Worker interval between refresh passes |
| `REFRESH_MAX_LISTINGS` | `0` | `0` = refresh **all** listings; a number caps each pass |
| `WORKER_RUN_ON_START` | `1` | Run one refresh immediately when the worker starts |
| `RETAILER_DELAY_S` / `RETAILER_TIMEOUT_S` | `1.0` / `25` | Polite delay / timeout for shop requests |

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
| PostgreSQL | `localhost:5433` | credentials from your local `.env` (see `.env.example`) |
| Adminer | http://localhost:8080 | database browser (System: PostgreSQL, prefilled) |
| Metabase | http://localhost:3000 | optional analytics UI; after first-run setup, add Postgres as a data source (host `postgres`, port 5432) |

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


**Backend layers** (dependencies point inward; details in [`ARCHITECTURE.md`](ARCHITECTURE.md)):


### Database (PostgreSQL)
![alt text](image-1.png)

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

## Limitations (honest list)

- **Retailers change.** Pages and APIs move; an adapter can break until
  updated.
- **One worker only.** The worker has no distributed lock — running two
  workers duplicates work and readings. (A Postgres advisory lock or
  per-listing claiming would be the fix; see Future scope.)
- **Refresh is sequential.** All listings are checked one-by-one with
  polite delays; slow at 10×.
- **No authentication or rate limiting** on the API; it is a local tool.
  Default Postgres credentials in Compose are for local development only.


## Future enhancements

1. **Worker safety at scale:** Postgres advisory lock (quick) → per-listing
   `FOR UPDATE SKIP LOCKED` claiming; unique index on listings; indexes on
   `readings(listing_id, observed_at)`.
2. **Proper migrations** (Alembic) and a **persistent scheduler job store**
   if exact cross-restart 6-hour anchoring is ever required.
3. **Resilience:** per-retailer rate-limit queues with backoff/jitter,
   retry policies, and alerting when a store’s `last_error` persists
   (adapter drift detection using the saved-response fixtures).
4. **Price intelligence:** drop alerts, price-change notifications,
   PIN-code-aware availability/pricing, “expected price” reference data
   per variant (enables stronger anomaly flagging).
6. **Productisation:** auth + rate limiting on the API, pinned image
   versions, secrets management, structured metrics/logging, and a
   queue-based worker (e.g. Celery/RQ) if refresh volume grows.

