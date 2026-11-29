"""Confronta il feed Xtrawine con le pagine vere: cosa distingue i prodotti vendibili."""
import collections, random, sys
sys.path.insert(0, ".")
from bacco.http import Client
c = Client(delay=0.7)
base = "https://www.xtrawine.com"
allp = []
for page in range(1, 150):
    d = c.json(f"{base}/products.json?limit=250&page={page}")
    if not d or not d.get("products"):
        break
    allp.extend(d["products"])
print("totale feed", len(allp))
def tags(p):
    t = p.get("tags") or []
    return [x.strip().lower() for x in (t.split(",") if isinstance(t, str) else t)]
def info(p):
    v = p["variants"]
    return dict(handle=p["handle"], price=v[0].get("price"), avail=any(x.get("available") for x in v),
                eu=("available_eu:boolean:true" in tags(p)), noteu=("available_eu:boolean:false" in tags(p)),
                pub=p.get("published_at"), title=p["title"])
rows = [info(p) for p in allp]
print("avail", collections.Counter(r["avail"] for r in rows))
print("eu true/false/none", collections.Counter((r["eu"], r["noteu"]) for r in rows))
print("avail x eu", collections.Counter((r["avail"], r["eu"], r["noteu"]) for r in rows))
tagc = collections.Counter(t.split(":")[0] for p in allp for t in tags(p) if ":" in t)
print("tag keys", tagc.most_common(25))
ph = [r for r in rows if "philipponnat" in r["handle"]]
for r in ph:
    js = c.json(f"{base}/products/{r['handle']}.js")
    print("PH", r, "| .js", (js or {}).get("price"), (js or {}).get("available"))
# campione: prodotti che passano il filtro attuale (avail e non noteu): la pagina si apre?
ok = [r for r in rows if r["avail"] and not r["noteu"]]
print("passano filtro attuale", len(ok))
random.seed(1)
bad = collections.Counter()
for r in random.sample(ok, min(60, len(ok))):
    js = c.json(f"{base}/products/{r['handle']}.js")
    good = bool(js) and js.get("available") and abs(js.get("price", 0) / 100 - float(r["price"])) < 0.01
    bad[(good, r["eu"])] += 1
    if not good:
        print("NON OK", r, "| .js", (js or {}).get("price") if js else None, (js or {}).get("available") if js else None)
print("campione (pagina ok?, tag eu true)", bad)
