"""Link e prezzi: il link porta alla scheda giusta e il prezzo è quello della pagina?"""
import collections, datetime as dt, gzip, json, os, random, re, sys
sys.path.insert(0, ".")
import requests
from bacco.site import decrypt_bytes
from bacco.db import DB
from bacco.http import Client
from bacco.extract import extract_product
from rapidfuzz import fuzz
h = requests.get("https://zzeno74.github.io/Bacco/?l=%d" % random.randint(1, 10**9), timeout=30).text
blob = json.loads(re.search(r"const BLOB = (\{.*?\});", h).group(1))
D = json.loads(gzip.decompress(decrypt_bytes(blob, os.environ["BACCO_PASSWORD"]))); W = D["wines"]
print("generated", D["generated"], len(W))
db = DB("data/bacco.db")
rows = db.c.execute("SELECT store, url, data, last_seen FROM products").fetchall()
last = {(s, u): ls for s, u, _, ls in rows}
raw = {(s, u): json.loads(d) for s, u, d, _ in rows}
today = dt.date.today()
print("\n== età dell'ultimo controllo del prezzo (giorni) per negozio, sui venditori pubblicati")
age = collections.defaultdict(collections.Counter)
sel = [(w, s) for w in W for s in w["sellers"]]
for w, s in sel:
    ls = last.get((s["store"], s["url"]))
    if ls is None:
        # vivino: url riscritto da fix_url
        cand = [k for k in last if k[0] == s["store"] and k[1].split("?")[0].split("/")[-1] == s["url"].split("?")[0].split("/")[-1]]
        ls = last[cand[0]] if cand else None
    d = (today - dt.date.fromisoformat(ls)).days if ls else -1
    age[s["store"]][min(d, 15)] += 1
for st, c in age.items():
    print(" ", st, sorted(c.items()))
print("\n== vivino: url salvato -> url mostrato")
vv = [(w, s) for w, s in sel if s["store"] == "vivino"]
for w, s in vv[:12]:
    k = [u for (st, u) in raw if st == "vivino" and raw[(st, u)]["name"] == w["name"]] or ["?"]
    print("  ", w["name"][:50], "| prezzo", s["price"], "| salvato", k[0], "| mostrato", s["url"], "| vivino_url", w.get("vivino_url"))
print("  host dei link vivino:", collections.Counter(re.sub(r"https?://([^/]+)/.*", r"\1", s["url"]) for _, s in vv).most_common(10))
print("  percorsi:", collections.Counter(re.sub(r"https?://[^/]+(/[a-z]+/).*", r"\1", s["url"]) for _, s in vv).most_common(10))
c = Client(delay=2)
random.seed(7)
for st in sorted({s["store"] for _, s in sel}):
    if st == "vivino": continue
    sample = random.sample([x for x in sel if x[1]["store"] == st], min(15, sum(1 for x in sel if x[1]["store"] == st)))
    res = collections.Counter()
    print(f"\n== {st}")
    for w, s in sample:
        r = c.get(s["url"])
        if r is None:
            res["pagina non trovata"] += 1; print("   ROTTO", s["url"]); continue
        if st in ("xtrawine",) and "/products/" in s["url"]:
            j = c.json(s["url"].split("?")[0] + ".json")
            try:
                v = [x for x in j["product"]["variants"] if x.get("available", True)] or j["product"]["variants"]
                price = float(v[0]["price"]); name = j["product"]["title"]
            except Exception:
                price, name = None, ""
        else:
            p = extract_product(r.text, s["url"], st)
            price, name = (p.price, p.name) if p else (None, "")
        sim = fuzz.token_set_ratio(w["name"].lower(), name.lower())
        ok = price is not None and abs(price - s["price"]) < 0.02
        res["prezzo uguale" if ok else "prezzo diverso"] += 1
        if sim < 70: res["nome diverso"] += 1
        if r.url.rstrip("/") != s["url"].rstrip("/"): res["redirect"] += 1
        if not ok or sim < 70:
            print(f"   {'OK' if ok else 'DIFF'} mostrato {s['price']} pagina {price} | {w['name'][:45]} || {name[:45]} | {s['url']} -> {r.url if r.url != s['url'] else ''}")
    print("  ", dict(res))
