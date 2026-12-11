import httpx, re, json
from bs4 import BeautifulSoup
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36","Accept-Language":"en-IN,en;q=0.9"}
def clean(s): return re.sub(r"\s+"," ",s or "").strip()
with httpx.Client(timeout=25,follow_redirects=True,headers=UA) as c:
 # Amazon search cards with prices
 r=c.get("https://www.amazon.in/s?k=Samsung+Galaxy+S25+256GB"); soup=BeautifulSoup(r.text,"lxml")
 cards=[]
 for div in soup.select("[data-component-type='s-search-result']"):
   h=div.select_one("h2 span") or div.select_one("h2")
   price=div.select_one(".a-price .a-offscreen")
   mrp=div.select_one(".a-text-price .a-offscreen")
   link=div.select_one("h2 a")
   if h and "Galaxy S25" in h.get_text(): cards.append({"title":clean(h.get_text()),"price":price.get_text(strip=True) if price else None,"mrp":mrp.get_text(strip=True) if mrp else None,"href":link["href"][:220] if link and link.has_attr("href") else None,"asin":div.get("data-asin")})
 cards=cards[:6]
 # one product page
 prod=None
 if cards and cards[0]["href"]:
   u="https://www.amazon.in"+cards[0]["href"] if cards[0]["href"].startswith("/") else cards[0]["href"]
   rp=c.get(u); sp=BeautifulSoup(rp.text,"lxml")
   def t(sel):
     e=sp.select_one(sel); return clean(e.get_text()) if e else None
   prod={"url":u,"status":rp.status_code,"title":t("#productTitle"),"price":t(".a-price .a-offscreen") or t("#corePrice_feature_div .a-offscreen"),"mrp":t(".a-text-price .a-offscreen"),"availability":t("#availability"),"seller":t("#sellerProfileTriggerId") or t("#merchant-info")}
 # Flipkart search cards
 rf=c.get("https://www.flipkart.com/search?q=Samsung+Galaxy+S25"); sf=BeautifulSoup(rf.text,"lxml")
 fcards=[]
 for a in sf.find_all("a",href=True):
   txt=clean(a.get_text(" "))
   if "Galaxy S25" in txt and "/p/" in a["href"] and "256 GB" in txt:
     # price often in nested div text with rupee
     m=re.findall(r"₹[\d,]+",txt)
     fcards.append({"text":txt[:260],"prices_in_card":m[:3],"href":a["href"][:220]})
     if len(fcards)>=4: break
 fprod=None
 if fcards:
   u="https://www.flipkart.com"+fcards[0]["href"] if fcards[0]["href"].startswith("/") else fcards[0]["href"]
   rp=c.get(u); sp=BeautifulSoup(rp.text,"lxml")
   # json-ld product?
   jlds=[s.string[:1200] if s.string else None for s in sp.find_all("script",type="application/ld+json")]
   fprod={"url":u,"status":rp.status_code,"json_ld":jlds[:2],"prices":re.findall(r"₹[\d,]+",rp.text)[:8]}
 # Vijay Sales shell: script srcs and api-like strings
 rv=c.get("https://www.vijaysales.com/search?q=Samsung+Galaxy+S25"); sv=BeautifulSoup(rv.text,"lxml")
 vs={"status":rv.status_code,"scripts":[s.get("src") for s in sv.find_all("script",src=True)][:15],
     "api_like":sorted(set(re.findall(r"(?:https?:)?//[^\s\"']*(?:/api/|graphql|search)[^\s\"']*",rv.text,re.I)))[:15],
     "snippet":clean(sv.get_text(" "))[:500]}
 out={"amazon_search_cards":cards,"amazon_product":prod,"flipkart_search_cards":fcards,"flipkart_product":fprod,"vijay_sales":vs}
 print(json.dumps(out,indent=2))
 open("docs/feasibility/product-probe.json","w").write(json.dumps(out,indent=2))
