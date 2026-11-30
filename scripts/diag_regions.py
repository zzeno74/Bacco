import collections, gzip, json, os, re, sys, random
sys.path.insert(0, ".")
import requests
from bacco.site import decrypt_bytes
h = requests.get("https://zzeno74.github.io/Bacco/", timeout=30).text
blob = json.loads(re.search(r"const BLOB = (\{.*?\});", h).group(1))
d = json.loads(gzip.decompress(decrypt_bytes(blob, os.environ["BACCO_PASSWORD"])))
W = d["wines"]
print("generated", d["generated"], "vini", len(W))
print("type", collections.Counter(w["type"] for w in W).most_common())
print("region", collections.Counter(w["region"] for w in W).most_common(25))
print("country", collections.Counter(w["country"] for w in W).most_common(10))
by = collections.Counter((w["sellers"][0]["store"], w["region"] is None, w["type"] is None) for w in W)
print("store,noregion,notype", sorted(by.items()))
pr = [w for w in W if w["region"] == "Piemonte" and w["type"] == "rosso"]
print("piemonte rossi", len(pr))
kw = re.compile(r"(?i)barolo|barbaresco|langhe|nebbiolo|barbera|dolcetto|roero|gattinara|ghemme|ruch|grignolino|freisa|pelaverga|alba")
cand = [w for w in W if kw.search(w["name"])]
print("nomi piemontesi", len(cand), collections.Counter((w["region"], w["type"]) for w in cand).most_common(10))
random.seed(2)
for w in random.sample([w for w in cand if not (w["region"] == "Piemonte" and w["type"] == "rosso")], 15):
    print("  MISS", w["name"], "|", w["region"], w["type"], w["sellers"][0]["store"])
