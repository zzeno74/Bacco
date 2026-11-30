"""Da dove arrivano regione/vitigni sbagliati: mostra il testo extra della pagina che li contiene."""
import gzip, json, os, re, sys
sys.path.insert(0, ".")
import requests
from bs4 import BeautifulSoup
from bacco.site import decrypt_bytes
from bacco.http import Client
from bacco.extract import _iter_jsonld, _is_product
h = requests.get("https://zzeno74.github.io/Bacco/", timeout=30).text
blob = json.loads(re.search(r"const BLOB = (\{.*?\});", h).group(1))
W = json.loads(gzip.decompress(decrypt_bytes(blob, os.environ["BACCO_PASSWORD"])))["wines"]
def pick(store, rx, field, val, k=2):
    out = []
    for w in W:
        for s in w["sellers"]:
            if s["store"] == store and re.search(rx, w["name"], re.I) and val in (w[field] if isinstance(w[field], list) else [w[field]]):
                out.append((w, s["url"])); break
        if len(out) >= k: break
    return out
cases = (pick("tannico", r"falanghina|beaune|saint joseph|nero d", "region", "Veneto")
         + pick("quadrifoglio", r"germania|austria|vin de france", "region", "Piemonte")
         + pick("bernabei", r"champagne|mistr|jermann", "grapes", "Nebbiolo")
         + pick("quadrifoglio", r"bolgheri|champagne|cigliano", "grapes", "Barbera"))
c = Client(delay=3)
for w, url in cases:
    print("\n=====", w["name"], "|", w["region"], w["grapes"], w["format_ml"], url)
    r = c.get(url)
    if r is None: print("  pagina non letta"); continue
    soup = BeautifulSoup(r.text, "lxml")
    culprits = [x for x in [w["region"]] + w["grapes"] if x]
    for d in _iter_jsonld(soup):
        if _is_product(d):
            s = json.dumps({k: d.get(k) for k in ("description", "category", "countryOfOrigin", "additionalProperty")}, ensure_ascii=False)
            for cpt in culprits:
                for m in re.finditer(re.escape(cpt), s, re.I):
                    print("  JSONLD", cpt, "…", s[max(0, m.start()-120):m.end()+60].replace("\n", " "))
    for row in soup.select("tr, li, dl div, dl")[:400]:
        if row.find_parent(["nav", "header", "footer"]) or (row.name == "li" and row.find("a")):
            continue
        txt = row.get_text(" ", strip=True)
        if row.name == "li" and ":" not in txt: continue
        if 3 < len(txt) < 140 and re.match(r"(?i)(vitign|uvaggio|grape|regione|region|nazione|paese|country|denominazione|formato|tipologia|colore|annata)", txt):
            par = ">".join(f"{p.name}.{'.'.join(p.get('class', []))[:30]}" for p in list(row.parents)[:4])
            print("  ROW", repr(txt[:120]), "| in", par)
