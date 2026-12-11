"""Browser spike (Milestone: vendor deep-dive).

Loads each vendor's REAL search/product page in a plain headless Chromium
(no stealth plugins, no CAPTCHA solving — if a page shows a bot wall we
record it and move on), captures Fetch/XHR network calls (especially
GraphQL/API request payloads) and the rendered DOM text around prices.

This is investigation tooling: what we OBSERVE here decides which adapters
can be built honestly. Output: docs/feasibility/browser-spike-vendors.json
"""
import json
import os
import re
import time

from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
QUERY = "Samsung Galaxy S25"

TARGETS = [
    ("vijay_sales", "https://www.vijaysales.com/search-listing?q=Samsung+Galaxy+S25", "direct"),
    ("samsung_india", "https://www.samsung.com/in/aisearch/?searchvalue=Galaxy%20S25", "direct"),
    ("oneplus_india", "https://www.oneplus.in/store/phone", "direct"),
    ("bajaj_electronics", "https://www.bajajelectronics.com/product/search?q=Samsung+Galaxy+S25", "direct"),
    ("croma_home", "https://www.croma.com/", "direct"),  # load test only (robots: no /searchB)
    ("reliance_home", "https://www.reliancedigital.in/", "direct"),  # load test only (robots: no /*?*)
    ("tatacliq", "https://www.tatacliq.com/", "searchbox"),
    ("poorvika", "https://poorvika.com/", "searchbox"),
    ("sangeetha", "https://www.sangeetha.com/", "searchbox"),
]

INTERESTING = re.compile(r"api|graphql|search|product|price", re.I)


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def try_searchbox(page, query):
    selectors = ["input[type='search']", "input[placeholder*='Search' i]",
                 "input[placeholder*='search' i]", "header input[type='text']",
                 "input[name='q']", "input[name='search']"]
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if loc.count() and loc.is_visible():
                loc.fill(query)
                page.keyboard.press("Enter")
                page.wait_for_timeout(5000)
                return f"used selector {sel}"
        except Exception:
            continue
    return "no search box found"


def spike_target(browser, name, url, mode):
    entry = {"target": name, "url": url, "mode": mode}
    captured = []

    def on_response(resp):
        try:
            if resp.request.resource_type not in ("xhr", "fetch"):
                return
            u = resp.url
            if not INTERESTING.search(u):
                return
            body_snippet = ""
            try:
                if "json" in (resp.headers.get("content-type") or "") or "graphql" in u:
                    body_snippet = clean(resp.text())[:600]
            except Exception:
                pass
            captured.append({
                "method": resp.request.method, "url": u[:300],
                "status": resp.status,
                "post_data": (resp.request.post_data or "")[:1200],
                "body_snippet": body_snippet,
            })
        except Exception:
            pass

    ctx = browser.new_context(user_agent=UA, locale="en-IN", viewport={"width": 1400, "height": 900})
    page = ctx.new_page()
    page.on("response", on_response)
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(6000)
        if mode == "searchbox":
            entry["searchbox"] = try_searchbox(page, QUERY)
            page.wait_for_timeout(4000)
        entry["final_url"] = page.url
        entry["title"] = page.title()
        body_text = clean(page.inner_text("body"))
        entry["blocked_markers"] = [
            m.group(0) for m in re.finditer(
                r"access denied|are you a human|captcha|verify you are human|robot check",
                body_text[:4000], re.I)][:3]
        entry["rupee_contexts"] = [
            body_text[max(0, m.start() - 100): m.start() + 40]
            for m in list(re.finditer(r"₹\s?[\d,]+", body_text))[:10]]
        links = []
        for a in page.locator("a[href]").all()[:400]:
            try:
                t = clean(a.inner_text())
                h = a.get_attribute("href") or ""
                if any(k in t for k in ("S25", "Galaxy", "iPhone", "OnePlus 15")) and len(links) < 8:
                    links.append({"text": t[:150], "href": h[:180]})
            except Exception:
                continue
        entry["product_links"] = links
        entry["body_snippet"] = body_text[:500]
    except Exception as e:
        entry["error"] = f"{type(e).__name__}: {e}"
    finally:
        entry["network_interesting"] = captured[:40]
        entry["network_count"] = len(captured)
        ctx.close()
    return entry


def main():
    os.makedirs("docs/feasibility", exist_ok=True)
    only = os.environ.get("SPIKE_ONLY", "")
    results = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for name, url, mode in TARGETS:
            if only and only not in name:
                continue
            print(f"== {name} ({mode}) {url}", flush=True)
            t0 = time.time()
            results[name] = spike_target(browser, name, url, mode)
            e = results[name]
            print(f"   done {time.time() - t0:.0f}s status-url={e.get('final_url', '')[:80]} "
                  f"network={e.get('network_count')} rupee_ctx={len(e.get('rupee_contexts', []))} "
                  f"links={len(e.get('product_links', []))} blocked={e.get('blocked_markers')} "
                  f"err={e.get('error')}", flush=True)
        browser.close()
    open("docs/feasibility/browser-spike-vendors.json", "w").write(json.dumps(results, indent=2, ensure_ascii=False))
    print("WROTE docs/feasibility/browser-spike-vendors.json")


if __name__ == "__main__":
    main()
