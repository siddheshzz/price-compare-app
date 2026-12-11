# Milestone 0 — Feasibility & API Investigation

Date probed: 2026-12-11 (local machine, plain `httpx` GET, browser UA, no proxies,
no CAPTCHA bypass, no stealth tooling). Raw outputs:
`docs/feasibility/probe-results.json`, `parse-results.json`, `product-probe.json`.
Scripts: `scripts/feasibility/probe.py`, `probe2_parse.py`, `probe3_products.py`.

> Only endpoints/responses actually observed are recorded below. Nothing was
> inferred from memory. Where access was denied, we stopped (per AGENT.md §4).

## Investigation table (AGENT.md §4 format)

| Retailer | API/endpoint discovered | Price retrieved | Access permitted | Recommended method |
|---|---|---|---|---|
| Amazon.in | No public JSON API observed. Server-rendered search `GET /s?k=Samsung+Galaxy+S25+256GB` (200, ~1.2 MB) and product pages `GET /dp/<ASIN>` (200). Prices in `.a-price .a-offscreen`. | Yes — search card + product page agreed: Galaxy S25 256GB ASIN `B0DSKKGS1Y` ₹62,899 (MRP shown ₹1,14,999) | robots.txt disallows only specific `/s?k=*&rh=…` patterns, not plain `/s?k=`; still treat as low-volume POC use only | **httpx + BeautifulSoup parser** (Milestone 2 candidate #1). No API key needed. |
| Flipkart | No public JSON API observed. Server-rendered search `GET /search?q=Samsung+Galaxy+S25` (200) and product pages (200) with JSON-LD `Product` (`offers.price`, `sku`, `color`, `availability`) **plus** `window.__INITIAL_STATE__`. | Yes, with a caveat — see below | robots.txt does not disallow `/search` for `*` | **Discovery via search HTML → product-page parser** (use visible selling price; JSON-LD price is unreliable, see caveat) |
| Croma | None observed | No — `403 Access Denied` on homepage and search | robots.txt: `Disallow: /searchB` — we do not use that path further | **Consensus Hybrid candidate.** Do not bypass the 403. |
| Reliance Digital | None observed | No — `403 Access Denied` on homepage and search | robots.txt broadly disallows `/*?*` query URLs | **Consensus Hybrid candidate.** Do not bypass the 403. |
| Vijay Sales | Adobe Commerce GraphQL (`/api/graphql`, storeView `vijay_sales`) named in the page config of the real search path `/search-listing?q=…` (observed M4). No query was sent or invented. | Not tested — no parser built | robots.txt allows search crawling generally | **Needs a browser Network-tab/Playwright spike** to observe the actual GraphQL search query before implementing. Until then: Consensus Hybrid candidate. Status: investigated, NOT tested. |

## Key caveats found by actually looking

1. **Flipkart prices need variant-card care (CORRECTED in M4).** For
   `Samsung Galaxy S25 5G (Navy, 256 GB)` (`pid=MOBHQCH6WUTZHHBH`, observed
   2026-12-11): JSON-LD `offers.price = 91499` is in fact the **base selling
   price** — it matches the 256GB variant card (struck MRP ₹1,14,999,
   selling ₹91,499) and the "Pay ₹91,499 • No Cost EMI" line. The ₹81,499
   seen first on the page belongs to the **128GB** variant card (MRP
   ₹1,04,999), and "Up to ₹70,150" is a conditional exchange/bank offer,
   excluded from the base price per AGENT.md §7. (The M0 draft misread
   this; M4's deeper probe corrected it.) → Parser cross-checks JSON-LD
   price against the current storage's variant card and refuses to guess
   if they disagree.
2. **Amazon search contains look-alikes.** `Galaxy S25 FE`, `S25 Ultra`,
   `Z Fold7`, OnePlus Nord etc. appear for an "S25 256GB" query. → Exact
   variant matching/validation (Milestone 1) is mandatory before saving
   any discovered listing.
3. **Croma preference in AGENT.md Milestone 2 is superseded by evidence:**
   Croma returned 403 and its robots.txt disallows `/searchB`. The easiest
   reliable first integration is Amazon (cleanest price markup), then Flipkart.

## Answers to AGENT.md Milestone 0 questions

- Which stores expose usable price data without a browser? **Amazon.in, Flipkart** (server-rendered HTML, today).
- Which endpoints are accessible and permitted? Search/product HTML above; no public price API was observed for any of the five. No endpoint is used that robots.txt disallows.
- Which stores require browser automation? **Vijay Sales** (JS shell; Playwright spike needed).
- Which stores block automation? **Croma, Reliance Digital** (403) → Consensus Hybrid.
- Recommended architecture: one common extraction format (§5) → per-retailer
  parser (`source` = `public_api`|`html`|`browser` labelled honestly; here:
  `html`) → validation (§7) → readings table → FastAPI → React dashboard.
  Scheduler only polls "enabled" listings at low frequency with delays.

## Saved real-response fixtures (for Milestone 2 tests)

- `backend/tests/fixtures/amazon_s25_256_search_card.html` — actual Amazon search-result card (ASIN `B0DSKKGS1Y`), 19 KB fragment.
- `backend/tests/fixtures/flipkart_s25_256_product.jsonld.json` — actual Flipkart JSON-LD block.
- `backend/tests/fixtures/flipkart_s25_256_price_snippet.html` — actual Flipkart visible-price fragment (₹81,499 / ₹91,499).

These are real observed responses, not mocks. Tests using them will be
labelled "saved real response tested", never "live tested".

## Implementation plan

- M1 Core backend (schema, catalogue, validation, pytest) — no retailer code yet.
- M2 Amazon parser (search-card + product page) against saved fixture, then one live run.
- M3 React dashboard against real readings from M2.
- M4 Flipkart parser (product page); Vijay Sales Playwright spike; Croma/Reliance stay Consensus-only.
- M5 Consensus Hybrid (submissions, dedupe, consensus/confidence/disputed/expiry).
- M6 APScheduler polling + store-health + stale (>12h) / hide (>48h) rules.
- M7 (optional) browser extension — only if M1–M6 work.

## Update — deep-dive browser spike (later session)

The table above is the M0/M4 snapshot and is superseded by
`docs/VENDOR-RESEARCH.md` after a Playwright/Chromium network-capture spike:
Vijay Sales search is an Unbxd JSON API (`mdm.vijaysales.com/.../unbxd-search/v1`,
callable via httpx — the GraphQL endpoint was not the search path), Samsung
India renders via JS (browser adapter), and OnePlus (mallapi), Sangeetha
(search/products API), Poorvika (SSR Next data), Tata CLiQ (search BFF) and
Bajaj Electronics (server-rendered cards) all became live adapters. Croma
and Reliance Digital return Access Denied even in Chromium and remain
Consensus/extension-only. See VENDOR-RESEARCH.md for per-vendor evidence.
