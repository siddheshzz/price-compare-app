import httpx, re, json, time
from bs4 import BeautifulSoup
UA={"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36","Accept-Language":"en-IN,en;q=0.9"}
candidates={
 "Samsung India (shop)":"https://shop.samsung.com/in",
 "Apple India":"https://www.apple.com/in/shop",
 "OnePlus India":"https://www.oneplus.in/store",
 "Tata CLiQ":"https://www.tatacliq.com",
 "Poorvika":"https://poorvika.com",
 "Bajaj Electronics":"https://www.bajajelectronics.com",
 "Sangeetha Mobiles":"https://www.sangeethamobiles.com",
 "Girias":"https://www.giriasindia.com",
}
out={}
with httpx.Client(timeout=20,follow_redirects=True,headers=UA) as c:
 for name,url in candidates.items():
  e={"home_url":url}
  try:
   r=c.get(url); soup=BeautifulSoup(r.text,"lxml")
   e.update(status=r.status_code, final=str(r.url)[:120], len=len(r.content),
     title=(soup.title.get_text(strip=True)[:120] if soup.title else None),
     blocked=bool(re.search(r"access denied|are you a human|robot check", r.text[:5000], re.I)),
     markers={"json_ld":"application/ld+json" in r.text, "next_data":"__NEXT_DATA__" in r.text,
              "initial_state":"__INITIAL_STATE__" in r.text or "__NUXT__" in r.text, "rupee":"₹" in r.text})
   forms=[]
   for f in soup.find_all("form")[:12]:
     inp=[i.get("name") for i in f.find_all("input") if i.get("name")]
     if any("search" in (i or "").lower() or "q"==(i or "") for i in inp) or "search" in (f.get("action") or "").lower():
        forms.append({"action":f.get("action"),"inputs":inp[:5]})
   e["search_forms"]=forms
   slinks=[]
   for a in soup.find_all("a",href=True):
     if "search" in a["href"].lower() and len(slinks)<5: slinks.append(a["href"][:160])
   e["search_links_sample"]=slinks
  except Exception as ex:
   e["error"]=f"{type(ex).__name__}: {ex}"
  out[name]=e; print(name, json.dumps(e)[:500], flush=True); time.sleep(1)
import os; os.makedirs("docs/feasibility",exist_ok=True)
open("docs/feasibility/vendor-homepage-probe.json","w").write(json.dumps(out,indent=2))
print("WROTE docs/feasibility/vendor-homepage-probe.json")
