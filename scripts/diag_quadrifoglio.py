import re, sys
sys.path.insert(0, ".")
from bacco.http import Client
from bacco.extract import extract_product
c = Client(delay=1.0)
b = "https://wine.il-quadrifogliostore.it"
r = c.get(b + "/robots.txt"); print("robots", r.text[:800] if r is not None else None)
for sm in ["/sitemap_index.xml", "/it/sitemap.xml", "/sitemap", "/1_index_sitemap.xml", "/it/1_it_0_sitemap.xml", "/sitemap.xml.gz"]:
    r = c.get(b + sm); print(sm, None if r is None else (r.status_code, r.text[:200].replace("\n", " ")))
r = c.get(b + "/it/")
if r is not None:
    print("generator", re.findall(r'<meta name="generator" content="([^"]+)"', r.text), "prestashop" in r.text.lower(), "woocommerce" in r.text.lower(), "magento" in r.text.lower())
    links = list(dict.fromkeys(re.findall(r'href="(https?://wine\.il-quadrifogliostore\.it/[^"#?]+)"', r.text)))
    print("links", len(links)); print("\n".join(links[:60]))
    prod = [l for l in links if re.search(r"\d+-[a-z0-9-]+\.html$|/prodott|/product", l)]
    for u in prod[:3]:
        r2 = c.get(u)
        if r2 is not None:
            p = extract_product(r2.text, u, "q")
            print("PRODUCT", u, p.to_dict() if p else None)
