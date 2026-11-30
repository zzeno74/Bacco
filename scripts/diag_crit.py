import collections, gzip, json, os, re, sys
sys.path.insert(0, ".")
import requests
from bacco.site import decrypt_bytes
h = requests.get("https://zzeno74.github.io/Bacco/?c=1", timeout=30).text
blob = json.loads(re.search(r"const BLOB = (\{.*?\});", h).group(1))
D = json.loads(gzip.decompress(decrypt_bytes(blob, os.environ["BACCO_PASSWORD"]))); W = D["wines"]
print("generated", D["generated"], len(W))
print("con critica", sum(bool(w.get("critics")) for w in W))
print("per critico", collections.Counter(k for w in W for k in (w.get("critics") or {})).most_common())
print("WS>=90", sum((w.get("critics") or {}).get("Wine Spectator", 0) >= 90 for w in W if isinstance((w.get("critics") or {}).get("Wine Spectator", 0), (int, float))))
print("veneto", sum(w["region"] == "Veneto" for w in W), "piemonte rossi", sum(w["region"] == "Piemonte" and w["type"] == "rosso" for w in W))
