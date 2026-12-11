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
| Samsung India (samsung.com/in) | Homepage redirects shop→samsung.com/in (200). `/in/aisearch/?searchvalue=…` 200 but **no prices** (₹ count 0–1); results are JS-loaded. Marketing page `/in/smartphones/galaxy-s25/` 200, also no buy prices | Browser Network-tab spike to find the shop/search API the page calls, then decide httpx vs Playwright | Needs spike |
| OnePlus India (oneplus.in) | `/store` + `/store/phone` 200. Page embeds a product index JSON (`OnePlus 15` → productCode `P1120174`, urlKey `oneplus-15`) but **₹ count 0** on listing/marketing pages — prices load via storefront JS/API | Browser Network-tab spike on the store item page to capture the price API + parameters | Needs spike |
| Tata CLiQ | Homepage 200 but a 14 KB JS shell, no server-rendered products | Browser/API spike (observe search XHRs in DevTools) | Needs spike |
| Poorvika | Homepage 200, Next.js (`__NEXT_DATA__`, pageProps CMS data, PIM CDN `img-prd-pim.poorvika.com`) — product search is JS/API-driven, no server-rendered cards found | Browser Network-tab spike to capture search/product API | Needs spike |
| Bajaj Electronics | Search form observed (`/product/search?q=…`); search page 200 but **zero** Galaxy results server-side (JS-loaded) | Browser/API spike | Needs spike |
| Sangeetha Mobiles | Redirects to sangeetha.com, 28 KB SPA shell, no server data | Browser/API spike | Needs spike |
| Vijay Sales | Real search path `/search-listing?q=…` (homepage link). Page config names an Adobe Commerce GraphQL endpoint (`/api/graphql`, storeView `vijay_sales`). Its AEM clientlib JS returns 293-byte stubs to httpx, so the actual query/variables were **not** observed and none were invented | DevTools Network tab (or headed Playwright) on `/search-listing` → capture the GraphQL request → implement adapter only if the observed call is a plain permitted GET/POST | Needs browser spike |
| Croma | 403 on homepage + search via httpx; robots.txt disallows `/searchB` | Legitimate paths only: (a) user-observed pages via the browser extension (M7 pattern, `source=browser`), (b) Consensus Hybrid, (c) periodic re-probe. No bypass | Consensus/extension only |
| Reliance Digital | 403 via httpx; robots.txt broadly disallows query URLs | Same as Croma | Consensus/extension only |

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
