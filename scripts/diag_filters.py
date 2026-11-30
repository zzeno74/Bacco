"""Prova ogni filtro del portale nel browser e confronta il conteggio con quello calcolato sui dati."""
import collections, gzip, json, os, re, subprocess, sys
sys.path.insert(0, ".")
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True, capture_output=True)
import requests
from playwright.sync_api import sync_playwright
from bacco.site import decrypt_bytes
PW = os.environ["BACCO_PASSWORD"]
h = requests.get("https://zzeno74.github.io/Bacco/", timeout=30).text
blob = json.loads(re.search(r"const BLOB = (\{.*?\});", h).group(1))
D = json.loads(gzip.decompress(decrypt_bytes(blob, PW))); W = D["wines"]
print("generated", D["generated"], len(W))
bad = 0
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1300, "height": 900})
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("https://zzeno74.github.io/Bacco/?n=2", wait_until="networkidle")
    pg.fill("#pw", PW); pg.click("#go"); pg.wait_for_selector("[data-count]", state="attached", timeout=90000); pg.wait_for_timeout(3000)
    pg.click("[data-tab=search]")
    cnt = lambda: int(pg.inner_text("[data-count]").replace(".", ""))
    def check(label, ui, exp):
        global bad
        ok = ui == exp; bad += not ok
        print(("OK " if ok else "KO "), label, "portale", ui, "atteso", exp)
    check("tutti", cnt(), len(W))
    for t in ["rosso", "bianco", "bollicine", "rosato", "dolce", "fortificato"]:
        pg.click(f"button[data-type={t}]"); pg.wait_for_timeout(300)
        check("tipo " + t, cnt(), sum(w["type"] == t for w in W))
    pg.click("#reset"); pg.wait_for_timeout(300)
    for sel, key, top in (("#f-region", "region", 25), ("#f-country", "country", 12), ("#f-grape", "grapes", 15), ("#f-format", "format_ml", 8)):
        if key == "grapes":
            vals = collections.Counter(g for w in W for g in w["grapes"]).most_common(top)
        else:
            vals = collections.Counter(w[key] for w in W if w[key]).most_common(top)
        for v, n in vals:
            pg.select_option(sel, str(v)); pg.wait_for_timeout(250)
            check(f"{key}={v}", cnt(), n)
        pg.select_option(sel, "")
    for s in D["stores"]:
        pg.select_option("#f-store", s); pg.wait_for_timeout(250)
        check("negozio " + s, cnt(), sum(any(x["store"] == s for x in w["sellers"]) for w in W))
    pg.select_option("#f-store", "")
    # combinazioni
    for t, r in (("rosso", "Toscana"), ("bianco", "Friuli-Venezia Giulia"), ("bollicine", "Champagne"), ("rosso", "Borgogna"), ("bianco", "Campania")):
        pg.click(f"button[data-type={t}]"); pg.select_option("#f-region", r); pg.wait_for_timeout(300)
        check(f"{t}+{r}", cnt(), sum(w["type"] == t and w["region"] == r for w in W))
        pg.click("#reset"); pg.wait_for_timeout(300)
    pg.check("#f-multi"); pg.wait_for_timeout(300); check("su più negozi", cnt(), sum(len(w["sellers"]) > 1 for w in W)); pg.click("#reset")
    pg.check("#f-offer"); pg.wait_for_timeout(300); check("solo offerte", cnt(), sum(any(s.get("offer") for s in w["sellers"]) for w in W)); pg.click("#reset")
    pg.check("#f-critic"); pg.wait_for_timeout(300); check("con critica", cnt(), sum(bool(w.get("critics")) for w in W)); pg.click("#reset")
    for q in ("rossi piemontesi", "bianchi toscani", "bollicine francesi", "champagne", "nebbiolo", "sassicaia"):
        pg.fill("#q", q); pg.wait_for_timeout(500); print("   cerca", repr(q), cnt())
    pg.fill("#q", "")
    print("errori JS", errs, "| filtri sbagliati:", bad)
    b.close()
