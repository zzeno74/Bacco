"""Quanti vini hanno punteggi della critica nel portale pubblicato, e un campione di pagine negozio."""
import collections, gzip, json, os, re, sys
sys.path.insert(0, ".")
import requests
from bacco.site import decrypt_bytes
from bacco.http import Client
h = requests.get("https://zzeno74.github.io/Bacco/", timeout=30).text
blob = json.loads(re.search(r"const BLOB = (\{.*?\});", h).group(1))
d = json.loads(gzip.decompress(decrypt_bytes(blob, os.environ["BACCO_PASSWORD"])))
cnt = collections.Counter(k for w in d["wines"] for k in (w.get("critics") or {}))
print("vini", len(d["wines"]), "con critica", sum(1 for w in d["wines"] if w.get("critics")), cnt.most_common())
# campione: pagine dei negozi che contengono 'Wine Spectator' o 'WS'
c = Client(delay=1.2)
samples = {"tannico": [], "callmewine": [], "bernabei": [], "xtrawine": [], "quadrifoglio": []}
for w in d["wines"]:
    for s in w["sellers"]:
        if s["store"] in samples and len(samples[s["store"]]) < 25 and (w.get("rating") or 0) == 0 and w["min_price"] > 40:
            samples[s["store"]].append(s["url"])
for st, urls in samples.items():
    hits = 0
    for u in urls:
        r = c.get(u)
        if r is None:
            continue
        t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", r.text, flags=re.S)
        txt = re.sub(r"<[^>]+>", " ", t)
        m = re.search(r"(?i).{0,80}(wine\s*spectator|\bWS\b\s*\d|suckling|parker|\bRP\b\s*\d).{0,80}", txt)
        if m:
            hits += 1
            if hits <= 3:
                print(st, u, "|", re.sub(r"\s+", " ", m.group(0)))
                # contesto HTML del primo punteggio
                mm = re.search(r"(?i).{0,300}(wine\s*spectator|suckling|parker).{0,200}", r.text, re.S)
                if mm: print("   HTML:", re.sub(r"\s+", " ", mm.group(0))[:500])
    print("STORE", st, "pagine con critica", hits, "/", len(urls))
