"""Diagnostica prezzi Xtrawine: confronta products.json, .js, pagina e mercato italiano."""
import json, re, sys
sys.path.insert(0, ".")
from bacco.http import Client
c = Client(delay=1.0)
base = "https://www.xtrawine.com"
d = c.json(f"{base}/products.json?limit=250&page=1") or {}
prods = d.get("products", [])
print("n products page1", len(prods))
cands = [p for p in prods if "zanella" in p["handle"]][:2] or prods[:2]
r = c.get(f"{base}/search?q=zanella&type=product")
if r is not None:
    hs = list(dict.fromkeys(re.findall(r'/products/([a-z0-9\-]+)', r.text)))[:3]
    print("search handles", hs)
else:
    hs = []
handles = hs or [p["handle"] for p in cands]
for h in handles[:3]:
    print("=====", h)
    j = c.json(f"{base}/products/{h}.json")
    if j:
        v = j["product"]["variants"][0]
        print("products/h.json price", v.get("price"), "compare", v.get("compare_at_price"), "taxable", v.get("taxable"), "avail?", v.get("available"))
    for loc in ["", "/it", "/en"]:
        js = c.json(f"{base}{loc}/products/{h}.js")
        if js:
            print(f"{loc or '/'} .js price(cents)", js.get("price"), "compare", js.get("compare_at_price"), "available", js.get("available"))
    r = c.get(f"{base}/products/{h}")
    if r is not None:
        print("final url", r.url)
        for m in re.findall(r'"price"\s*:\s*"?([\d.,]+)', r.text)[:5]:
            print("page price token", m)
        for m in re.findall(r'(?:priceCurrency|currency)"\s*:\s*"([A-Z]{3})', r.text)[:3]:
            print("currency", m)
        m = re.search(r'Shopify\.currency\s*=\s*({[^}]+})', r.text)
        print("Shopify.currency", m.group(1) if m else None)
        m = re.search(r'Shopify\.country\s*=\s*"([A-Z]+)"', r.text)
        print("Shopify.country", m.group(1) if m else None)
        txt = re.sub(r"<[^>]+>", " ", r.text)
        for m in re.findall(r"(\d{1,4},\d{2})\s*€|€\s*(\d{1,4},\d{2})", txt)[:8]:
            print("visible €", m)
    r = c.get(f"{base}/products/{h}?country=IT&currency=EUR")
    if r is not None:
        m = re.search(r'Shopify\.country\s*=\s*"([A-Z]+)"', r.text)
        print("with ?country=IT ->", m.group(1) if m else None, re.findall(r'"price"\s*:\s*"?([\d.,]+)', r.text)[:3])
# localization endpoint
r = c.get(f"{base}/browsing_context_suggestions.json")
print("context", r.text[:300] if r is not None else None)
