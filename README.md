# Indian Smartphone Price Comparison — POC

Mini "Skyscanner for smartphones" POC. See `AGENT.md` for the brief and
`docs/FEASIBILITY.md` for the Milestone 0 investigation (what actually works).

Built incrementally, one milestone per commit:

- [x] M0 Feasibility investigation — `docs/FEASIBILITY.md`
- [ ] M1 Core backend (SQLite/schema, catalogue, validation, pytest)
- [ ] M2 First real retailer (Amazon — see feasibility report)
- [ ] M3 React comparison dashboard
- [ ] M4 Additional retailers (Flipkart; Vijay Sales spike; Croma/Reliance = Consensus-only unless access changes)
- [ ] M5 Consensus Hybrid (community submissions)
- [ ] M6 Basic automation (scheduler, store health, stale rules)
- [ ] M7 Optional browser extension

Run instructions will be added per milestone. No paid APIs, no proxies,
no CAPTCHA/anti-bot bypass; robots.txt-disallowed paths are not used.
Real, saved-response, mock and untested states are always labelled honestly.
