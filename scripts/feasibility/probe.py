import httpx, re, json, time
from urllib.parse import quote

UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language":"en-IN,en;q=0.9"}
retailers={
 "Amazon.in": {"robots":"https://www.amazon.in/robots.txt","search":"https://www.amazon.in/s?k="+quote("Samsung Galaxy S25 256GB")},
 "Flipkart": {"robots":"https://www.flipkart.com/robots.txt","search":"https://www.flipkart.com/search?q="+quote("Samsung Galaxy S25")},
 "Croma": {"robots":"https://www.croma.com/robots.txt","search":"https://www.croma.com/searchB?q="+quote("Galaxy S25")+":relevance&text="+quote("Galaxy S25")},
 "Reliance Digital": {"robots":"https://www.reliancedigital.in/robots.txt","search":"https://www.reliancedigital.in/search?q="+quote("Samsung Galaxy S25")},
 "Vijay Sales": {"robots":"https://www.vijaysales.com/robots.txt","search":"https://www.vijaysales.com/search?q="+quote("Samsung Galaxy S25")},
}
out={}
client=httpx.Client(timeout=20, follow_redirects=True, headers=UA)
for name,cfg in retailers.items():
    entry={}
    for label,url in [("robots",cfg["robots"]),("search",cfg["search"])]:
        try:
            r=client.get(url)
            body=r.text[:300000]
            entry[label]={
              "url":url, "final_url":str(r.url), "status":r.status_code,
              "content_type":r.headers.get("content-type"), "len":len(r.content),
              "markers":{
                "captcha_or_botwall": bool(re.search(r"captcha|are you a human|verify you are human|robot check|enter the characters", body, re.I)),
                "json_ld": bool(re.search(r"application/ld\+json", body, re.I)),
                "next_data": "__NEXT_DATA__" in body,
                "nuqta_or_api_hint": bool(re.search(r"/api/|graphql|search.*json", body, re.I)),
                "price_inr_hint": bool(re.search(r"₹|Rs\.|INR|price", body)),
                "403_text": "403" in body[:2000],
              },
              "title": (re.search(r"<title[^>]*>(.*?)</title>", body, re.I|re.S).group(1).strip()[:200] if label=="search" and re.search(r"<title[^>]*>(.*?)</title>", body, re.I|re.S) else None),
              "robots_sample": body[:800] if label=="robots" else None,
              "body_sample_snippet": re.sub(r"\s+"," ", body)[:600] if label=="search" else None,
            }
        except Exception as e:
            entry[label]={"url":url,"error":f"{type(e).__name__}: {e}"}
        time.sleep(1)
    out[name]=entry
    print(name, json.dumps(entry,indent=1)[:2000], flush=True)
open("docs/feasibility/probe-results.json","w").write(json.dumps(out,indent=2))
print("WROTE docs/feasibility/probe-results.json")
