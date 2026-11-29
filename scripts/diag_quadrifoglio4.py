import sys
sys.path.insert(0, ".")
import requests
from bacco.http import UA
u = "https://wine.il-quadrifogliostore.it/it/supertuscan/139-antinori-le-mortelle-poggio-alle-nane-2023-maremma-toscana-igt.html"
for name, hdr in [("bacco", {"User-Agent": UA, "Accept-Language": "it-IT,it;q=0.9"}),
                  ("full", {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                            "Accept-Language": "it-IT,it;q=0.9", "Accept-Encoding": "gzip, deflate", "Connection": "keep-alive"})]:
    s = requests.Session()
    h = s.get("https://wine.il-quadrifogliostore.it/it/", headers=hdr, timeout=30)
    r = s.get(u, headers=hdr, timeout=30, allow_redirects=True)
    print(name, "home", h.status_code, len(h.content), "| prod", r.status_code, len(r.content), r.url[-40:], dict((k, v) for k, v in r.headers.items() if k.lower() in ("content-type", "content-encoding", "content-length", "server", "location", "set-cookie", "cf-ray")))
    print("   ", r.text[:300].replace("\n", " "))
