# PROJECT: Indian Smartphone Price Comparison – POC (Proof of Concept)

## ROLE

Act as a senior full-stack engineer with expertise in Python, web automation, API investigation, and React.

I want to build a small, locally running Proof of Concept (POC) for an automated smartphone price comparison platform in India.

Think of it as a mini Skyscanner for smartphones.

**The primary objective is to prove whether we can automatically collect real-time or periodically updated smartphone prices from multiple Indian retailers without manually maintaining product URLs or prices.**

This is an experimental project, not a production application.

Prioritize:
- Working demonstrations over elaborate architecture.
- Real data over mocked data.
- Automation over manual entry.
- Simple implementation over unnecessary abstractions.
- Free and open-source tools.
- Clear documentation of what works and what doesn't.

Do not overengineer the application.

---

# 1. WHAT I WANT TO PROVE

The POC should answer these questions:

1. Can we automatically discover smartphone product listings on retailer websites?
2. Can we retrieve prices directly through publicly accessible APIs or JSON endpoints?
3. Can we inspect Network requests in browser Developer Tools to identify how retailers retrieve product prices?
4. If direct APIs aren't available, can Playwright retrieve prices from actual product pages?
5. Can we correctly identify the exact phone variant?
6. Can we compare prices across multiple retailers?
7. If automated retrieval is unavailable, can a community-powered Consensus Hybrid approach provide useful price observations?

The project should demonstrate these capabilities with actual working examples.

Do not claim something works unless it has been tested.

---

# 2. PRODUCTS TO SUPPORT

Initially include these phones:

### Samsung
- Galaxy S25: 128 GB, 256 GB, 512 GB
- Galaxy S25 Ultra: 256 GB, 512 GB, 1 TB

### OnePlus
- OnePlus 15: 256 GB, 512 GB

### Apple
- iPhone 18 Pro: 256 GB, 512 GB, 1 TB, 2 TB
- iPhone 18 Pro Max: 256 GB, 512 GB, 1 TB, 2 TB

Important:
- Treat each model, RAM, storage and colour combination as a separate variant.
- Do not invent configurations.
- Discover available colours and RAM configurations where possible.
- Mark unavailable or unverified variants clearly.
- Do not assume that every retailer sells every variant.

Keep the initial product catalogue small and easy to modify.

---

# 3. RETAILERS

Investigate these five Indian retailers:

1. Amazon.in
2. Flipkart
3. Croma
4. Reliance Digital
5. Vijay Sales

Do not assume that all five can be automated.

The POC should demonstrate the best available acquisition method for each retailer.

If one retailer cannot be accessed or automated, document the reason instead of wasting time trying to bypass its restrictions.

---

# 4. FIRST PRIORITY: INVESTIGATE RETAILER APIS

Before writing scraping code, investigate how these websites retrieve product information and prices.

I specifically want to explore whether we can directly access the APIs that retailer websites use internally to display product prices.

## Network tab investigation

Use Chrome Developer Tools:

1. Open the retailer's actual product page.
2. Open Inspect → Network.
3. Select Fetch/XHR.
4. Reload the page.
5. Examine requests related to:
   - Product details.
   - Pricing.
   - Inventory.
   - Product variants.
   - Seller information.
   - Search results.
6. Inspect request URLs, methods, parameters and JSON responses.

Determine whether the price is loaded through:
- A public API.
- A publicly accessible JSON endpoint.
- GraphQL.
- An internal endpoint.
- Server-rendered HTML.
- JavaScript/browser-generated content.

For every retailer, prepare a small investigation report:

| Retailer | API/endpoint discovered | Price retrieved | Access permitted | Recommended method |
|---|---|---|---|---|
| Amazon | Actual findings | Yes/No | Findings | Method |
| Flipkart | Actual findings | Yes/No | Findings | Method |
| Croma | Actual findings | Yes/No | Findings | Method |
| Reliance Digital | Actual findings | Yes/No | Findings | Method |
| Vijay Sales | Actual findings | Yes/No | Findings | Method |

Do not invent endpoints or pretend to have inspected requests you haven't actually observed.

### Important restrictions

- Use only free tools.
- Do not use paid APIs.
- Do not use proxies.
- Do not bypass CAPTCHA or anti-bot systems.
- Do not bypass authentication or access restrictions.
- Respect applicable website terms and robots.txt.
- Do not attempt to defeat rate limits.
- Use publicly accessible endpoints only when permitted for the intended use.

If a retailer blocks access, stop and report it.

The purpose is to understand the technical feasibility, not defeat website protections.

---

# 5. DATA COLLECTION STRATEGY

Use this priority:

1. Publicly accessible and permitted API.
2. Product JSON-LD or structured HTML data.
3. Playwright browser automation where permitted.
4. Consensus Hybrid community submissions.

Do not build five complicated scraping systems immediately.

Start with whichever retailer offers the easiest reliable integration.

## Common extraction format

Every acquisition method should return a consistent object:

```python
{
    "title": "Samsung Galaxy S25 256GB Navy",
    "price": 74999,
    "mrp": 84999,
    "in_stock": True,
    "seller": "Retailer",
    "condition": "new",
    "source": "public_api",
    "product_url": "actual_observed_url",
    "observed_at": "timestamp"
}
```

The example is illustrative only. Never use its values as actual product data.

---

# 6. CONSENSUS HYBRID – WHEN AUTOMATION IS NOT POSSIBLE

This is an important part of the POC.

If a retailer cannot be automated, I still want the application to demonstrate an alternative.

Call this feature **Consensus Hybrid**.

Users should be able to submit:

- Phone model.
- Storage.
- Colour.
- Retailer.
- Product URL.
- Observed price.
- Seller.
- Stock status.
- Optional screenshot.

The application should combine independent observations.

### Example

| Contributor | Observed price |
|---|---:|
| User A | ₹74,999 |
| User B | ₹74,999 |
| User C | ₹75,499 |

The application should identify the agreement and display:

- Consensus price.
- Number of independent observations.
- Confidence level.
- Last reported time.
- Community-reported label.

### Basic validation

- Reject incorrect phone variants.
- Reject obviously suspicious prices.
- Avoid duplicate submissions.
- Give recent submissions more weight.
- Do not allow repeated submissions from one person to inflate confidence.
- Mark conflicting submissions as disputed.
- Expire old observations.

Important: Community consensus is not retailer verification.

Clearly distinguish:
- Automatically retrieved prices.
- Community-reported prices.
- Manually entered test data.

Do not build a complicated reputation or rewards system in this POC.

---

# 7. PRICE VALIDATION

Implement basic but meaningful validation.

The following must be checked:

1. Exact brand.
2. Exact model.
3. Exact storage.
4. RAM when known.
5. Colour when known.
6. New condition only.
7. Exclude refurbished, renewed and open-box products.
8. Exclude conditional bank discounts, exchange offers and coupon offers from the base selling price.
9. Identify the seller.
10. Distinguish unavailable products from out-of-stock products.

Look-alike protection:

- S25 ≠ S25+
- S25 ≠ S25 Ultra
- S25 ≠ S25 FE
- S25 ≠ S25 Edge
- iPhone Pro ≠ iPhone Pro Max

If a price is more than 40% below or 10% above the reference price, flag it for review.

If it changes by more than 15% from the previous accepted observation, flag it.

Do not display suspicious readings as confirmed lowest prices.

For the POC, a simple validation module and unit tests are sufficient.

---

# 8. TECH STACK

Use:

### Backend
- Python 3.12
- FastAPI
- Playwright
- SQLite
- SQLAlchemy
- pytest
- httpx
- BeautifulSoup

### Frontend
- React
- Vite
- TypeScript

### Scheduling
- APScheduler, only if needed for the demonstration.

Everything must run locally.

No paid services or APIs.

Avoid Docker, Redis, PostgreSQL, cloud infrastructure and unnecessary deployment complexity for now.

---

# 9. SIMPLE DATABASE

Use SQLite.

Create only the tables necessary for the POC:

### products
- id
- brand
- model

### variants
- id
- product_id
- ram_gb
- storage_gb
- colour

### stores
- id
- name

### listings
- id
- variant_id
- store_id
- product_url
- external_product_id
- enabled

### readings
- id
- listing_id
- price
- mrp
- in_stock
- seller
- source
- status
- observed_at
- reason

### community_submissions
- id
- variant_id
- store_id
- price
- product_url
- seller
- in_stock
- submitted_at
- status

Add a simple consensus calculation.

Keep price readings append-only.

Do not introduce unnecessary database complexity.

---

# 10. AUTOMATIC PRODUCT DISCOVERY

I do not want to manually enter every product URL.

For the POC, demonstrate whether automatic product discovery is possible.

Try:

1. Searching retailer websites for the phone model.
2. Inspecting permitted search APIs.
3. Extracting product URLs from search results.
4. Matching the discovered listing against the internal phone catalogue.
5. Saving successfully validated listings.

Do not invent product URLs or product IDs.

If automated discovery is blocked, explain it and use a small, clearly documented set of actual product URLs as test inputs.

The goal is to establish whether full automation is feasible.

---

# 11. FRONTEND

Build a simple, clean comparison dashboard.

### Main page

Filters:
- Brand.
- Model.
- Storage.
- Colour.

Comparison table:

| Store | Price | MRP | Availability | Last checked | Source |
|---|---:|---:|---|---|---|

Sort by lowest valid price.

Show:
- Store name.
- Actual price.
- MRP.
- Stock status.
- Last verified time.
- Source type.
- Link to retailer.

Use distinct source labels:

- API
- Browser
- Community

If a price is unavailable, show the reason.

Stale after 12 hours.

Hide observations older than 48 hours.

### Consensus Hybrid page

Show community submissions and calculated consensus prices.

Allow users to submit a new observation.

Keep this interface simple.

### Store status page

Show:

- Store.
- Acquisition method.
- Last successful retrieval.
- Last error.
- Whether automation works.

Do not build a complicated admin panel.

---

# 12. POC MILESTONES

Work one milestone at a time.

After each milestone:
- Show what was implemented.
- Show actual test output.
- Explain what works.
- Explain what could not be tested.
- Stop and wait for my approval.

## Milestone 0 – Feasibility investigation

No coding initially.

Investigate all five retailers.

Explore their Network requests and publicly accessible APIs.

Find out:
- Which stores expose usable price data?
- Which endpoints are accessible and permitted?
- Which stores require browser automation?
- Which stores block automation?
- Which stores need Consensus Hybrid?

Deliver:
- Feasibility report.
- API investigation findings.
- Recommended architecture.
- Small implementation plan.

Do not invent findings.

Stop and wait for approval.

## Milestone 1 – Core backend

Implement:
- SQLite schema.
- Product and variant catalogue.
- Common data format.
- Price validation.
- Reading history.
- Unit tests.

Demonstrate look-alike title rejection.

Stop and show pytest output.

## Milestone 2 – First real retailer integration

Choose the easiest retailer based on Milestone 0 findings.

Prefer Croma if it is feasible.

Implement one working acquisition method.

Test against an actual saved HTML or JSON response from the retailer.

Show the extracted:
- Product title.
- Price.
- MRP.
- Stock.
- Seller.
- Source.

Clearly distinguish real-page tests from mocked tests.

If real-page testing is impossible, say so.

Stop and wait.

## Milestone 3 – React comparison dashboard

Connect FastAPI to React.

Show actual readings from Milestone 2.

Implement filters, price sorting and source labels.

Stop and demonstrate.

## Milestone 4 – Additional retailers

Integrate the remaining feasible retailers one at a time.

Investigate each retailer before implementing it.

Do not force integrations where access is restricted.

Stop after each integration and show test output.

## Milestone 5 – Consensus Hybrid

Implement:
- Community submission form.
- Basic duplicate detection.
- Consensus calculation.
- Confidence levels.
- Disputed observations.
- Expiration.

Demonstrate with sample community observations clearly marked as test data.

Stop and show test output.

## Milestone 6 – Basic automation

Implement:
- Periodic fetching.
- Request delays.
- Store health tracking.
- Last successful retrieval.
- Error handling.
- Stale data detection.

Keep scheduling simple.

Stop and demonstrate.

## Milestone 7 – Optional browser extension

Only if the earlier milestones work.

Create a small browser extension that can send an open supported retailer page's observed product information to the local API.

This is an optional experiment, not a requirement for completing the core POC.

---

# 13. TESTING RULES

Use pytest.

Test:
- Correct product matching.
- Incorrect model rejection.
- Storage mismatch.
- Colour mismatch.
- RAM mismatch.
- Suspicious price rejection.
- Out-of-stock handling.
- Duplicate observations.
- Consensus calculation.
- Stale readings.
- API failures.

For each integration, report one of:

- Unit tested.
- Mock tested.
- Saved real response tested.
- Live retailer tested.
- Not tested.

Never claim a real retailer integration works based only on mock data.

---

# 14. IMPORTANT DEVELOPMENT RULES

1. This is a POC, not a production platform.
2. Keep the code understandable and easy to modify.
3. Avoid unnecessary abstractions.
4. Do not build features that are not needed to prove feasibility.
5. Automation is the primary objective.
6. Manual entry is only a fallback.
7. Investigate Network requests before implementing scraping.
8. Do not invent APIs, URLs, product IDs or prices.
9. Use only free and open-source tools.
10. Respect website access restrictions.
11. Maintain a clear distinction between real and sample data.
12. Ask before assuming a retailer's page structure.
13. Show actual test output after every milestone.
14. Stop after each milestone and wait for approval.
15. Be honest about technical limitations.

---

# FINAL GOAL

At the end of this POC, I want to have a locally running application where I can select a smartphone and compare its prices across Indian retailers.

I want to demonstrate that:

- Prices can be retrieved automatically from at least one real retailer.
- Different acquisition techniques can be evaluated.
- Product variants are correctly identified.
- Prices can be compared and validated.
- Community consensus can fill gaps where automation is unavailable.
- The architecture can support additional retailers later.

I do not expect all five retailers to work.

I expect an honest technical demonstration of what is achievable.

**START WITH MILESTONE 0: FEASIBILITY AND API INVESTIGATION.**

Do not start coding until you present the findings and receive my approval.