# Vendor research — expanding beyond Amazon/Flipkart (2026-12-11)

Method (same rules as M0): plain `httpx` GETs with a browser UA from this
machine, robots.txt respected, only paths actually linked/observed on the
sites were probed, **no CAPTCHA/anti-bot bypass, no invented URLs, queries
or endpoints**. Raw outputs: `docs/feasibility/vendor-homepage-probe.json`,
`vendor-search-probe.json`, `vendor-focused-probe.json`; reproducibility
scripts in `scripts/feasibility/probe_vendors.py` / `probe_vendors2.py`.

## Findings per vendor

| Vendor | What was actually observed | Best acquisition method | Status |
|---|---|---|---|
| **Girias** (giriasindia.com) | Homepage 200. Search links observed on homepage (`/search?q=apple`). `GET /search?q=Samsung+Galaxy+S25` → 200, server-rendered cards e.g. `GALAXY S25 (12/256) … ₹90,999 7% off ₹84,999`. Product page 200 with explicit labels `MRP Price: ₹ 90,999` / `Girias Price: ₹ 91,499` | httpx HTML parser (search cards + labelled product prices). **Caveat:** card price (₹84,999) ≠ product-page label (₹91,499 > MRP) — inconsistent/pincode-dependent data; validation flags price>MRP instead of showing it as confirmed | **Implemented + live-tested** (`adapters/girias.py`): discovery saved S25 256GB/512GB; 8/128 card correctly rejected (RAM mismatch vs observed 12GB); 256GB reading ₹91,499 is **flagged** (price > MRP) — Girias prices also vary between fetches, so treat Girias as indicative |
| **Apple India** (apple.com/in) | `GET /in/shop/buy-iphone` 200; links to `/in/shop/buy-iphone/iphone-18-pro`. That page (200, ~808 KB) embeds a JSON variant list: 32 entries `{sku, partNumber, price.fullPrice, name}` covering iPhone 18 Pro + Pro Max × 256GB/512GB/1TB/2TB × colours, prices ₹164,900–₹329,900 | httpx parser over the embedded variant JSON (one page, all variants → `fetch_all`) | **Implemented + live-tested** (`adapters/apple.py`): discovery 32 candidates → 8 catalogue readings; iPhone 18 Pro 256GB ₹164,900 accepted |
| Samsung India (samsung.com/in) | Browser spike: aisearch renders 8 product cards with prices (`₹81499.00 … MRP: ₹74999.00` — Samsung's own data, flagged downstream). Its XHR search API 403s to plain httpx (Akamai) | **Browser adapter** (`adapters/browser.py` Playwright fetcher + `adapters/samsung.py`, source=browser) | **Implemented + live-tested**: 8 candidates → 6 saved; S25 128GB ₹81,499 flagged price>MRP |
| OnePlus India (oneplus.in) | Browser spike captured `POST mallapi.oneplus.in/v2/api/rest/mallweb/category/goods/fetch` (category CAT00005010) — **callable via plain httpx**. SKUs carry nowPrice/originalPrice/hasStock | mallapi JSON adapter (source=public_api) | **Implemented + live-tested**: OnePlus 15 256GB ₹85,999, 512GB ₹93,999 accepted |
| Tata CLiQ | Browser search-box spike: navigates to `/search/?text=…`; XHR `GET searchbff.tatacliq.com/products/mpl/search?searchText=<q>:relevance:inStockFlag:true&channel=WEB` — **callable via httpx**, items carry sellingPrice/mrpPrice | Search-BFF adapter (source=public_api) | **Implemented**; today phone queries return accessories only (0 catalogue matches — validation rejects them honestly) |
| Poorvika | Browser spike: search navigates to `/<q>/s?slug=<q>&q=<q>`; that page is SSR'd and its `__NEXT_DATA__` hits carry name/selling_price/mrp-list/stock_status/slug — **fetchable via plain httpx** | Next-data parser adapter (source=html) | **Implemented + live-tested**: S25 search 40 hits → 11 saved (S25 Ultra 512GB ₹149,999) |
| Bajaj Electronics | Form `/product/search?q=…` observed; single-token brand queries (q=Samsung/q=iPhone) are server-rendered with title anchors + card prices; exact-phrase queries return empty; S25 (base) not stocked, iPhone 18 Pro Max stocked | HTML card parser with brand-token search retry | **Implemented + live-tested**: iPhone 18 Pro discovery 32 saved; 2TB ₹329,900 (some colours out of stock) |
| Sangeetha Mobiles | Browser spike: search XHR `POST /b/customer/api/search/products {keyword,type,offset,limit,pinCode}` — **callable via httpx**; items item_fullname/sale_price/mrp/product_id; product URL pattern verified 200 | JSON API adapter (source=public_api) | **Implemented + live-tested**: iPhone 18 Pro 256GB ₹161,400 accepted |
| Vijay Sales | Browser spike captured the real search call: `GET mdm.vijaysales.com/web/api/search/unbxd-search/v1?q=…` (Unbxd; fields title/vsp/mrp/sku/productUrl) — **callable via plain httpx** (the GraphQL endpoint was a red herring for search). Galaxy S25/OnePlus 15 phones absent from its index (accessories only, rejected by validation) | Unbxd JSON adapter (source=public_api) | **Implemented + live-tested**: iPhone 18 Pro ₹159,900 accepted (vs Apple ₹164,900) |
| Croma | 403 via httpx **and** Access Denied page in headless Chromium (browser spike); robots.txt disallows `/searchB` | Legitimate paths only: (a) user-observed pages via the browser extension (generic JSON-LD extractor), (b) Consensus Hybrid, (c) periodic re-probe. No bypass/stealth | Consensus/extension only |
| Reliance Digital | 403 via httpx **and** Access Denied in Chromium; robots.txt broadly disallows query URLs | Same as Croma | Consensus/extension only |

## How the “needs spike” vendors can be unlocked (in order)

1. **DevTools Network tab (manual, 5 min each):** open the retailer's real
   search/product page in Chrome → Inspect → Network → Fetch/XHR → reload →
   find the search/price request → record URL, method, params and a sample
   JSON response. If it is a permitted, keyless JSON endpoint, that becomes
   an `adapters/` parser (httpx) with a saved-response fixture test.
2. **Headed Playwright (no stealth):** if the page only renders with JS but
   loads normally in a real browser profile, automate *that normal load*
   (wait for selectors), stop at any CAPTCHA, and parse the DOM. This is
   the `browser` source, honestly labelled.
3. **Browser extension observations:** extend the M7 extension's generic
   extractor (JSON-LD/title/visible price) to Croma/Reliance/Vijay product
   pages the *user* opens — data comes from pages a human already loaded.
4. **Brand stores as the source:** Apple/Samsung/OnePlus official stores
   (above) can cover models even when multi-brand retailers block us.
5. **Consensus Hybrid** remains the fallback for everything else (M5).

Nothing here uses paid APIs, proxies or anti-bot bypasses. Access can
change over time — re-running the probe scripts is the periodic check.
