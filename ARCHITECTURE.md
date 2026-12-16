# Architecture — production-grade modular POC

Dependency rule: **arrows point inward**. Outer layers depend on inner ones;
the domain knows nothing about frameworks, databases or retailers.

```
┌──────────────────────────── frontend (Vite/React/TS) ───────────────────────────┐
│ types.ts · lib/format.ts                                                         │
│ api/        client (base URL) · catalogue · prices · community   (HTTP only)     │
│ hooks/      useCatalogue · useCompare · useCommunity               (state/data)  │
│ components/ PhoneSelector · ComparisonTable (UI only)                       │
│ App.tsx     composition + filter/page state only                                  │
└─────────────────────────────────────┬────────────────────────────────────────────┘
                                      │ HTTP/JSON (CORS from Settings)
┌──────────────────────────── backend (FastAPI) ──────────────────────────────────┐
│ api/          PRESENTATION: routers per resource, DTO schemas, dependencies     │
│               (get_db, get_registry) — thin, no business logic                  │
│      │                                                                          │
│ application/ USE CASES: PriceService · DiscoveryService · CommunityService ·    │
│      │        RefreshService · catalogue seeding                               │
│      │   depends on: domain + ports + infrastructure.repositories               │
│ domain/       PURE: Extraction format · title matching · validation ·           │
│ ports/        consensus maths · RetailerAdapter Protocol · RetailerBlocked      │
│      ▲                    ▲                                                      │
│ adapters/    AmazonAdapter · FlipkartAdapter (search/fetch_product             │
│ infrastructure/ models (SQLAlchemy) · database (engine) · repositories          │
└─────────────────────────────────────────────────────────────────────────────────┘
        ▲
        │  adapters/registry.py — the ONLY store-name -> concrete-class mapping,
        │  wired in the composition root (api.dependencies / main.create_app)

main.create_app(settings) = composition root: builds engine, seeds catalogue,
mounts routers, CORS from Settings. (The timer lives in the separate worker process.)
```

## Backend layers

| Layer | Path | Responsibility | Must not import |
|---|---|---|---|
| config | `app/config.py` | `Settings` from env (DB URL, CORS, HTTP politeness, scheduler) — single env-reading point | anything in `app/` |
| domain | `app/domain/` | Extraction format, `parse_title`, `validate`, pure `compute_consensus` | fastapi, sqlalchemy, httpx, bs4 (test-enforced in `tests/test_modular.py`) |
| ports | `app/ports/` | `RetailerAdapter` Protocol (`search`, `fetch_product`), `RetailerBlocked` | concrete retailers, frameworks |
| adapters | `app/adapters/` | `HttpFetcher`/`BrowserFetcher` (injectable, polite delays); per-retailer parsers + adapter classes (Amazon, Flipkart, Apple, Girias, Vijay Sales, OnePlus, Sangeetha, Poorvika, Tata CLiQ, Bajaj, Samsung); `registry.build_registry(settings)` | application/api |
| infrastructure | `app/infrastructure/` | SQLAlchemy models, engine/session, repositories (all querying in one place) | api, adapters |
| application | `app/application/` | Use-case services: record/compare prices, discovery, community submissions, refresh loop | concrete adapters (registry injected; test-enforced), fastapi |
| api | `app/api/` | Routers per resource, pydantic DTOs, `get_db`/`get_registry` dependencies, CORS | retailer modules directly |

Pragmatic note: application services receive repositories (infrastructure
objects) via constructors. That keeps SQL out of services without a DI
framework; swapping storage means rewriting `infrastructure/` only.

## Request flows

**Compare (read):** `ComparisonTable` (store name = link to `product_url`)
← `useCompare` ← `GET /compare` ← `PriceService.get_compare` (repositories →
latest reading per listing → one row per store, lowest valid first;
stale >12h flagged, >48h hidden) ← PostgreSQL.

**Discovery (write):** button → `POST /discover/{store}` →
`DiscoveryService` → `adapter.search(query)` → catalogue pre-filter
(look-alikes skipped before extra requests) → capped `adapter.fetch_product`
→ `PriceService.record_extraction` (domain validation) → append-only reading.

**Automation:** the standalone **worker process** (`app/worker.py`, Compose
service `worker`, same backend image, `python -m app.worker`) runs
`RefreshService` on a timer — once at startup (configurable), then every
`PRICE_REFRESH_HOURS` — re-fetching *all* enabled listings via the registry
and updating store health (`last_success_at`/`last_error`); one failure
never kills the run. The web process itself never schedules anything.

## Adding a retailer (the modular payoff)

1. `app/adapters/<retailer>.py`: pure parsers `parse_search_cards(html)` /
   `parse_product_html(html, url)` returning `Extraction`, plus a class
   implementing `RetailerAdapter` (`search`, `fetch_product`) using the
   injected `HttpFetcher`. Observe real pages first — never guess selectors
   or endpoints (see `docs/FEASIBILITY.md` for the method).
2. Register it: one line in `adapters/registry.py`.
3. Seed the store row in `application/catalogue_service.STORES`.
4. Tests: saved-real-response fixture test (labelled honestly) + synthetic
   parser tests. No service/router/frontend changes needed — the store
   appears in `/compare`, discovery, refresh and the UI automatically.

## Frontend modules

`types.ts` (contracts) · `lib/format.ts` (INR/storage formatting) ·
`api/` (catalogue/prices over a shared `client.ts`) · `hooks/`
(data fetching/state) · `components/` (`PhoneSelector`, `ComparisonTable`:
two columns — clickable store name and price, lowest highlighted on top) ·
`App.tsx` (composition only). The page intentionally has no action buttons;
refresh/discovery happen in the backend (worker process + API).

## Configuration (env)

| Var | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://<user>:<password>@<host>:5432/<db>` (via env) | storage (PostgreSQL; tests use temp SQLite) |
| `CORS_ORIGINS` | `http://localhost:5173` | allowed frontend origins |
| `RETAILER_DELAY_S` / `RETAILER_TIMEOUT_S` | `1.0` / `25` | polite fetch pacing |
| `PRICE_REFRESH_HOURS` / `REFRESH_MAX_LISTINGS` / `WORKER_RUN_ON_START` | `6` / `0`=all / `1` | worker timer (separate process) |

## Testing by layer

Domain rules: `tests/test_validation.py`, `test_consensus.py` (pure).
Adapters: saved-real-response + synthetic tests (`test_amazon.py`,
`test_flipkart.py`) — never claim live from mocks. Services: fake-adapter
injection (`test_scheduler.py`). Architecture rules: `test_modular.py`.
API: `test_api.py` (TestClient round-trip).

## Coding standards (enforced, not aspirational)

Run everything with `bash scripts/check.sh` (also in CI, `.github/workflows/ci.yml`):

- **No magic strings:** statuses, sources, store/brand/model names, conditions
  and labels exist once in `domain/constants.py` (`StrEnum`s) and are imported
  everywhere; the frontend mirrors them in `lib/constants.ts` (incl. endpoint
  builders). `tests/test_modular.py` scans all production Python and fails on
  any quoted enum value outside `constants.py`. Legitimate remaining strings:
  CSS selectors inside adapters and human-readable copy in UI/error messages.
- **Python:** Ruff lint (`E,F,I,UP,SIM,B`; line length 100) + `ruff format`,
  configs in `backend/pyproject.toml`. Naming: `snake_case` modules/functions,
  `PascalCase` classes, layering rules tested in `test_modular.py`.
- **Frontend:** ESLint flat config (`typescript-eslint` recommended) +
  `tsc --strict` build. Naming (test-enforced): `PascalCase.tsx` components,
  `use*.ts` hooks, camelCase `api/`/`lib/` modules.
- **Editor:** `.editorconfig` (UTF-8, LF, 4-space Python / 2-space TS).

## Known POC limits (honest)

Worker is a separate process but still single-instance (no distributed
locking — run only one worker); PostgreSQL for runtime
data (the test suite uses throwaway SQLite files for speed). Eleven
retailers have live adapters (see `docs/VENDOR-RESEARCH.md` for how each
was unlocked — site search JSON APIs where they exist, SSR data, or a
browser-rendered adapter for Samsung). Croma/Reliance Digital remain
Consensus/extension-only (403 + robots, Access Denied even in Chromium).
See `docs/FEASIBILITY.md` (M0 snapshot) and `docs/VENDOR-RESEARCH.md`.


## Runtime catalogue and listing verification

- `domain/matching.py` — `build_patterns(products)` turns the live catalogue
  into title patterns (most specific first) plus a generic look-alike guard
  (a model followed by Pro/Max/Ultra/+/FE/… is a different phone).
- `domain/listing_match.py` — pure confidence score for a new store listing
  (model/storage exact, brand in title, RAM, product page confirmed, price vs
  other stores' median). ≥ 75 → `auto_approved`, else `pending_review`;
  validation rejection → `rejected` (sticky, never re-fetched).
- `application/catalogue_matcher.py` — builds the patterns from the DB once
  per service instance; used by price, discovery and refresh services.
- `application/product_discovery_service.py` — searches every registered
  store for one product (per-store isolation, product `discovery_state`).
  Called by `POST /admin/products` (FastAPI background task) and by
  `python -m app.worker discover` (daily GitHub Actions workflow).
- `application/refresh_service.py` — refreshes only verified listings and
  re-checks that each page still shows the listing's variant.
- `api/routers/admin.py` — `X-Admin-Key` protected (`api/dependencies.require_admin`,
  constant-time compare, disabled when `ADMIN_KEY` is empty).
- Migrations: `infrastructure/database._add_missing_columns` adds the new
  columns and indexes idempotently on startup (SQLite + PostgreSQL), including
  `readings(listing_id, observed_at)` and a unique `(variant_id, store_id, product_url)`
  index that makes `get_or_create` race-safe.

## Variants, user requests, protection

- Variants are RAM + storage pairs. `PriceService.new_variant_spec` decides
  whether a store title shows a size of a catalogue phone we do not list yet
  (exact model + brand, real storage size, sane RAM, no accessory/refurbished
  words); discovery then creates it (`source=discovered`).
  `VariantRepository.find_matching` refuses to guess when a title has no RAM
  but two RAM sizes exist for that storage.
- `domain/query_parse.py` (pure) turns a typed query into brand / model / RAM /
  storage; `application/request_service.py` stores one request per person
  (`product_requests`, salted IP hash) and calls `add_product` at the threshold
  (`source=user_request`); `api/routers/requests.py` then queues discovery.
- `api/ratelimit.py`: per-IP sliding-window limiter (in-process); the client IP
  is the last `X-Forwarded-For` hop (the one the platform appended).
- `require_admin` now also guards `/readings`, `/discover/*`, `/automate/*`.
