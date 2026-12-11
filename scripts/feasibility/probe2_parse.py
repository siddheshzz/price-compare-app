import httpx, re, json
from bs4 import BeautifulSoup
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36","Accept-Language":"en-IN,en;q=0.9"}
targets={
 "Amazon.in":"https://www.amazon.in/s?k=Samsung+Galaxy+S25+256GB",
 "Flipkart":"https://www.flipkart.com/search?q=Samsung+Galaxy+S25",
 "Vijay Sales":"https://www.vijaysales.com/search?q=Samsung+Galaxy+S25",
 "Croma_home":"https://www.croma.com/",
 "Reliance_home":"https://www.reliancedigital.in/",
}
out={}
with httpx.Client(timeout=25,follow_redirects=True,headers=UA) as c:
 for name,url in targets.items():
  try:
   r=c.get(url); soup=BeautifulSoup(r.text,"lxml")
   links=[]
   for a in soup.find_all("a",href=True):
     t=a.get_text(" ",strip=True)
     if t and ("S25" in t or "Galaxy" in t): links.append({"text":t[:180],"href":a["href"][:250]})
     if len(links)>=8: break
   scripts=[s.get("src") for s in soup.find_all("script",src=True)][:20]
   jsonld=[]
   for s in soup.find_all("script",type="application/ld+json"):
     jsonld.append(s.string[:500] if s.string else None)
   out[name]={"status":r.status_code,"final":str(r.url),"len":len(r.content),
     "s25_links":links,"json_ld_count":len(jsonld),"json_ld_sample":jsonld[:2],
     "has_price_symbol": "₹" in r.text,
     "embedded_json_state_ids":[m[:40] for m in re.findall(r"__NEXT_DATA__|window\.__[^\" ]+__\s*=|self\.__next_f",r.text)][:5],
     "api_like_urls":sorted(set(re.findall(r'"(https?://[^"]*(?:/api/|graphql)[^"]*)"',r.text)))[:10]}
   print("\n===",name,out[name]["status"],out[name]["len"],"jsonld",out[name]["json_ld_count"],"pricesym",out[name]["has_price_symbol"])
   for l in links: print(" -",l)
   if jsonld: print(" JSONLD:",jsonld[0])
  except Exception as e: out[name]={"error":str(e)}; print(name,"ERR",e)
open("docs/feasibility/parse-results.json","w").write(json.dumps(out,indent=2))
