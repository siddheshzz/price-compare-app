# Indian Smartphone Price Comparison — POC

Mini "Skyscanner for smartphones" POC. See `AGENT.md` for the brief and
`docs/FEASIBILITY.md` for the Milestone 0 investigation (what actually works).

Built incrementally, one milestone per commit:

- [x] M0 Feasibility investigation — `docs/FEASIBILITY.md`
- [x] M1 Core backend (SQLite/schema, catalogue, validation, pytest) — `backend/`, 18 tests passing
- [x] M2 First real retailer (Amazon — see feasibility report) — live tested 2026-12-11: 16 candidates → 6 saved, 10 look-alikes skipped
- [x] M3 React comparison dashboard — filters, per-store lowest-valid table, source labels, stale flags, store-status page; build + live API check passed
- [x] M4 Additional retailers — Flipkart live tested (₹91,499 S25 256GB); Vijay Sales GraphQL observed, browser spike still needed (not tested); Croma/Reliance remain Consensus-only (403)
- [x] M5 Consensus Hybrid (community submissions) — form, dedupe, one-vote-per-contributor consensus/confidence/disputed/expiry; 7 tests + live API check with sample data
- [x] M6 Basic automation (scheduler, store health, stale rules) — opt-in APScheduler (`ENABLE_SCHEDULER=1`), `POST /automate/refresh-now`, per-store health tracking; live refresh of 15 listings passed
- [x] M7 Optional browser extension — `extension/` (MV3; syntax-validated, not yet loaded in a real browser — see its README)

## Backend (M1+)

```bash
pip install -r backend/requirements.txt
python3 -m pytest backend/tests -q          # 18 tests (M1)
cd backend && uvicorn app.main:app --reload --port 8000
# GET /health  GET /catalogue  GET /stores  POST /readings  GET /compare?variant_id=N
npm install --prefix frontend && npm run dev --prefix frontend   # http://localhost:5173
python3 scripts/run_amazon_live.py                                # live Amazon discovery
```

No paid APIs, no proxies,
no CAPTCHA/anti-bot bypass; robots.txt-disallowed paths are not used.
Real, saved-response, mock and untested states are always labelled honestly.
