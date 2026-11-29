import re, sys
sys.path.insert(0, ".")
from bacco.http import Client
from bacco.adapters.sitemap import _fetch_xml, LOC
from bacco.extract import extract_product
c = Client(delay=1.0)
for sm in ["https://www.vino.com/sitemap.xml"]:
    xml = _fetch_xml(c, sm)
    print("len", len(xml), "index?", "<sitemapindex" in xml, xml[:300].replace("\n", " "))
    locs = LOC.findall(xml)
    print("locs", len(locs), locs[:15])
    for sub in locs[:4]:
        x2 = _fetch_xml(c, sub)
        l2 = LOC.findall(x2)
        print("  sub", sub, len(l2), l2[:5])
r = c.get("https://www.vino.com/")
if r is not None:
    links = list(dict.fromkeys(re.findall(r'href="(https://www\.vino\.com/[^"]+)"', r.text)))
    print("home links sample", [l for l in links if re.search(r"/\d+|vino|wine", l)][:15])
for name in ["Carrefour"]:
    pass
