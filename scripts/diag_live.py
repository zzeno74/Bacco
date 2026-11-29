"""Scarica il portale pubblicato, lo decifra e cerca alcune bottiglie."""
import gzip, json, os, re, sys
sys.path.insert(0, ".")
import requests
from bacco.site import decrypt_bytes
h = requests.get("https://zzeno74.github.io/Bacco/", timeout=30, headers={"Cache-Control": "no-cache"}).text
blob = json.loads(re.search(r"const BLOB = (\{.*?\});", h).group(1))
d = json.loads(gzip.decompress(decrypt_bytes(blob, os.environ["BACCO_PASSWORD"])))
print("generated", d["generated"], "vini", len(d["wines"]), "offerte", len(d["offers"]))
for q in ["philipponnat", "zanella"]:
    for w in d["wines"]:
        if q in w["name"].lower():
            print(q, "|", w["name"], w.get("vintage"), [(s["store"], s["price"]) for s in w["sellers"]])
