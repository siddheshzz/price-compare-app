# Optional browser extension (Milestone 7)

Sends the product info *visible on the currently open* product page to the
local backend (`POST /readings`, `source="browser"`). Dedicated extractors
exist for Amazon.in/Flipkart; a generic JSON-LD extractor covers Croma,
Reliance Digital, Vijay Sales, Girias and Apple India product pages — the
legitimate route for sites that block server-side fetching, since the
user's own browser already loaded the page. It performs no fetching of its
own and never interacts with CAPTCHAs.

## Load it (Chrome/Edge/Brave)

1. Start the backend: `cd backend && uvicorn app.main:app --port 8000`
2. Open `chrome://extensions`, enable **Developer mode**.
3. **Load unpacked** → select this `extension/` folder.
4. Open a product page (e.g. an Amazon `/dp/...` page), click the extension
   icon → **Extract from this page** → **Send to local POC**.

Honest status: manifest/JS syntax-validated, **not yet loaded in a real
browser during this session** — first real load is the user's 2-minute check.
Search-results pages are intentionally unsupported (product pages only).
