"""Focused reproducible probe: Girias product labels + Apple buy-page variants.
Saved summary: docs/feasibility/vendor-focused-probe.json
"""
import httpx, json, re, os

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept-Language": "en-IN,en;q=0.9"}
GIRIAS_URL = "https://www.giriasindia.com/product/mobiles-laptops--and--accessories/samsung/smartphones/galaxy-s-25-12-256-s-931-bc-mobile-phone-samsung/67e2a5f0afcc000fd17af096"
APPLE_URL = "https://www.apple.com/in/shop/buy-iphone/iphone-18-pro"
out = {}
os.makedirs("docs/feasibility", exist_ok=True)
os.makedirs("backend/tests/fixtures", exist_ok=True)
with httpx.Client(timeout=30, follow_redirects=True, headers=UA) as c:
    from bs4 import BeautifulSoup
    r = c.get(GIRIAS_URL)
    soup = BeautifulSoup(r.text, "lxml")
    text = re.sub(r"\s+", " ", soup.get_text(" "))
    m = re.search(r"MRP Price:\s*₹\s*[\d,]+ Girias Price:\s*₹\s*[\d,]+", text)
    out["girias_product"] = {"url": GIRIAS_URL, "status": r.status_code,
                             "labels": m.group(0) if m else None,
                             "title": soup.title.get_text(strip=True) if soup.title else None}
    # Girias search card fragment (real, saved as fixture)
    r2 = c.get("https://www.giriasindia.com/search?q=Samsung+Galaxy+S25")
    s2 = BeautifulSoup(r2.text, "lxml")
    card = next((a for a in s2.find_all("a", href=True) if "galaxy-s-25-12-256" in a["href"]), None)
    if card:
        open("backend/tests/fixtures/girias_s25_256_search_card.html", "w").write(str(card))
        out["girias_search_card_bytes"] = len(str(card))
    # Apple variants segment fixture (real embedded JSON region, trimmed)
    r3 = c.get(APPLE_URL)
    pat = re.compile(r'\{"sku":"[^"]+","partNumber":"[^"]+","price":\{"fullPrice":[\d.]+\},"category":"iphone","name":"[^"]+"\}')
    seg = ",".join(pat.findall(r3.text))
    open("backend/tests/fixtures/apple_iphone18pro_variants.html", "w").write(f"<html><body><script>{seg}</script></body></html>")
    rows = [(m.group(4).replace("\xa0", " "), m.group(3), m.group(1))
            for m in re.finditer(r'"sku":"([^"]+)","partNumber":"([^"]+)","price":\{"fullPrice":([\d.]+)\},"category":"iphone","name":"([^"]+)"', r3.text)]
    out["apple"] = {"url": APPLE_URL, "status": r3.status_code, "variant_count": len(rows),
                    "sample": rows[:3], "unique_prices": sorted(set(x[1] for x in rows))}
open("docs/feasibility/vendor-focused-probe.json", "w").write(json.dumps(out, indent=2, ensure_ascii=False))
print(json.dumps(out, indent=2, ensure_ascii=False))
