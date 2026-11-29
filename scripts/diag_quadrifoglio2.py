import sys
sys.path.insert(0, ".")
from bacco.http import Client
from bacco.adapters.sitemap import _fetch_xml, LOC
from bacco.extract import extract_product
c = Client(delay=1.0)
x = _fetch_xml(c, "https://wine.il-quadrifogliostore.it/1_it_0_sitemap.xml")
locs = LOC.findall(x)
print("n", len(locs), x[:200].replace("\n", " "))
import collections, re
print(collections.Counter(re.sub(r"[0-9]+", "N", "/".join(u.split("/")[3:5])) for u in locs).most_common(15))
print("\n".join(locs[:10])); print("\n".join(locs[-10:]))
cand = [u for u in locs if re.search(r"/\d+-", u)][:2]
for u in cand:
    r = c.get(u)
    if r is not None:
        p = extract_product(r.text, u, "q"); print("PRODUCT", u, p.to_dict() if p else "nessun dato strutturato")
r = c.get("https://www.vivino.com/api/explore/explore?country_code=IT&currency_code=EUR&min_rating=4.3&page=1")
print("vivino explore", None if r is None else r.status_code)
r2 = c.s.get("https://www.vivino.com/", timeout=30); print("vivino home", r2.status_code, r2.headers.get("server"), r2.text[:150].replace("\n", " "))
