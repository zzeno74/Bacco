import sys
sys.path.insert(0, ".")
from bacco.http import Client
c = Client(delay=0.8)
base = "https://www.xtrawine.com"
found = []
for page in range(1, 120):
    d = c.json(f"{base}/products.json?limit=250&page={page}")
    if not d or not d.get("products"):
        break
    for p in d["products"]:
        if "zanella" in p["handle"]:
            found.append(p)
print("found", len(found))
for p in found:
    v = p["variants"][0]
    js = c.json(f"{base}/products/{p['handle']}.js")
    r = c.s.get(f"{base}/products/{p['handle']}", timeout=30)
    print(p["handle"], "| feed price", v.get("price"), "avail", v.get("available"), "pub", p.get("published_at"), "upd", p.get("updated_at"),
          "| .js", (js or {}).get("price"), (js or {}).get("available"), "| page", r.status_code, r.url[-60:], "| tags", p.get("tags")[:6] if isinstance(p.get("tags"), list) else p.get("tags"))
