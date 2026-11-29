import sys
sys.path.insert(0, ".")
from bacco.http import Client
from bacco.adapters.sitemap import product_urls, crawl_urls
c = Client(delay=1.0)
urls = product_urls(c, ["https://wine.il-quadrifogliostore.it/1_index_sitemap.xml"], [".html"], 12)
for p in crawl_urls(c, "quadrifoglio", urls[:6]):
    print(p.to_dict())
