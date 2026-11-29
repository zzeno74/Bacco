import re, sys
sys.path.insert(0, ".")
from bacco.http import Client
from bacco.adapters.sitemap import product_urls
c = Client(delay=1.0)
urls = product_urls(c, ["https://wine.il-quadrifogliostore.it/1_index_sitemap.xml"], [".html"], 40)
print("sample urls", urls[:8])
for u in urls[5:8]:
    r = c.get(u)
    if r is None:
        print("fail", u); continue
    t = r.text
    print("=====", u, len(t))
    print("ld+json", len(re.findall("ld\\+json", t)), "itemprop price", re.findall(r'itemprop="price"[^>]*', t)[:2])
    print("data-product", re.findall(r'data-product="([^"]{0,300})', t)[:1])
    print("meta price", re.findall(r'<meta[^>]+(?:price|og:)[^>]+>', t)[:6])
    print("h1", re.findall(r"<h1[^>]*>(.*?)</h1>", t, re.S)[:1])
    print("prices", re.findall(r'class="[^"]*(?:price|regular)[^"]*"[^>]*>\s*([^<]{1,40})', t)[:8])
    for m in re.finditer(r"ld\+json[^>]*>(.{0,500})", t, re.S):
        print("LD", m.group(1).replace("\n", " ")[:500])
