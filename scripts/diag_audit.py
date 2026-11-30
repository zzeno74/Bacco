"""Controllo a tappeto della classificazione sul portale pubblicato."""
import collections, gzip, json, os, re, sys, random
sys.path.insert(0, ".")
import requests
from bacco.site import decrypt_bytes
from bacco.normalize import APPELLATIONS, ITALIAN_REGIONS, strip_accents
h = requests.get("https://zzeno74.github.io/Bacco/?x=%d" % random.randint(1, 10**9), timeout=30).text
blob = json.loads(re.search(r"const BLOB = (\{.*?\});", h).group(1))
d = json.loads(gzip.decompress(decrypt_bytes(blob, os.environ["BACCO_PASSWORD"])))
W = d["wines"]; N = len(W)
st = lambda w: w["sellers"][0]["store"]
print("generated", d["generated"], "vini", N)
for f in ("type", "region", "country", "grapes", "format_ml"):
    miss = [w for w in W if not w[f]]
    print(f"\n== {f}: mancante {len(miss)} ({100*len(miss)/N:.1f}%)", collections.Counter(st(w) for w in miss).most_common())
print("\ntype", collections.Counter(w["type"] for w in W).most_common())
print("country", collections.Counter(w["country"] for w in W).most_common(20))
print("region", collections.Counter(w["region"] for w in W).most_common(45))
print("format", collections.Counter(w["format_ml"] for w in W).most_common(20))
print("store", collections.Counter(st(w) for w in W).most_common())
print("venditori per vino", collections.Counter(len(w["sellers"]) for w in W).most_common())
dup = [w for w in W if len({s["store"] for s in w["sellers"]}) < len(w["sellers"])]
print("gruppi con due prodotti dello stesso negozio", len(dup), [ (w["name"][:50], [s["store"] for s in w["sellers"]]) for w in dup[:8]])
print("vitigni per vino", collections.Counter(min(len(w["grapes"]), 8) for w in W).most_common())

def show(title, items, k=25):
    print(f"\n## {title}: {len(items)}")
    random.seed(1)
    for w in random.sample(items, min(k, len(items))):
        print("  -", w["name"][:90], "|", w["type"], "|", w["region"], "|", w["country"], "|", ",".join(w["grapes"][:3]), "|", w["format_ml"], "|", st(w))

low = lambda w: strip_accents(w["name"].lower())
# controlli indipendenti (liste scritte apposta, non quelle usate per classificare)
RED = r"\b(barolo|barbaresco|brunello|amarone|chianti|nebbiolo|sangiovese|primitivo|aglianico|nero d.avola|cabernet|merlot|syrah|shiraz|pinot nero|pinot noir|barbera|dolcetto|malbec|tempranillo|zinfandel|taurasi|sagrantino|cannonau|negroamaro|lagrein|teroldego|valpolicella|ripasso|bolgheri rosso|rosso di montalcino|vino nobile)\b"
WHITE = r"\b(chardonnay|sauvignon blanc|riesling|pinot grigio|pinot gris|gewurztraminer|vermentino|fiano|greco di tufo|falanghina|verdicchio|soave|gavi|arneis|timorasso|friulano|ribolla|pecorino|chablis|sancerre|albarino|gruner|kerner|muller|trebbiano|grillo|lugana|nascetta|erbaluce|carricante|etna bianco|vernaccia)\b"
SPARK = r"\b(champagne|franciacorta|prosecco|spumante|metodo classico|brut|cremant|cava|trentodoc|pas dose|satèn|saten|extra dry|dosaggio zero|blanc de blancs|blanc de noirs)\b"
SWEET = r"\b(passito|vin santo|sauternes|tokaj|recioto|moscato d.asti|vendemmia tardiva|late harvest|icewine|eiswein|ice wine)\b"
ROSE = r"\b(rosato|rose|chiaretto|rosado|cerasuolo d.abruzzo)\b"
FORT = r"\b(porto|port|marsala|sherry|madeira|jerez|banyuls)\b"
exp = []
for w in W:
    n = low(w); e = None
    if re.search(SPARK, n): e = "bollicine"
    elif re.search(SWEET, n): e = "dolce"
    elif re.search(FORT, n): e = "fortificato"
    elif re.search(ROSE, n): e = "rosato"
    elif re.search(WHITE, n) and not re.search(RED, n): e = "bianco"
    elif re.search(RED, n) and not re.search(WHITE, n): e = "rosso"
    if e and w["type"] != e:
        exp.append((e, w))
print("\n## tipologia diversa da quella attesa dal nome:", len(exp), collections.Counter((e, w["type"]) for e, w in exp).most_common(20))
for (e, t), c in collections.Counter((e, w["type"]) for e, w in exp).most_common(12):
    print(f"  [{e} -> {t}] es:", [w["name"][:70] for ee, w in exp if ee == e and w["type"] == t][:6])

# regione: denominazione nel nome che indica un'altra regione
REG = {"Piemonte": r"\b(barolo|barbaresco|langhe|roero|gattinara|ghemme|monferrato|dogliani|nizza|barbera d.(alba|asti)|dolcetto d.alba|gavi)\b",
       "Toscana": r"\b(brunello|montalcino|chianti|bolgheri|vino nobile|morellino|maremma|toscana|carmignano|vernaccia)\b",
       "Veneto": r"\b(amarone|valpolicella|soave|prosecco|valdobbiadene|recioto|bardolino|custoza)\b",
       "Lombardia": r"\b(franciacorta|valtellina|lugana|oltrepo|sforzato|sfursat)\b",
       "Trentino-Alto Adige": r"\b(alto adige|sudtirol|trentino|trentodoc|teroldego|lagrein)\b",
       "Friuli-Venezia Giulia": r"\b(collio|friuli|colli orientali|ramandolo|picolit)\b",
       "Sicilia": r"\b(etna|sicilia|marsala|pantelleria|cerasuolo di vittoria|nero d.avola)\b",
       "Campania": r"\b(taurasi|greco di tufo|fiano di avellino|irpinia|falanghina|campania|lacryma)\b",
       "Puglia": r"\b(salento|manduria|primitivo|negroamaro|puglia|castel del monte)\b",
       "Abruzzo": r"\b(montepulciano d.abruzzo|abruzzo|trebbiano d.abruzzo|cerasuolo d.abruzzo|pecorino)\b",
       "Marche": r"\b(verdicchio|conero|rosso piceno|marche|lacrima di morro)\b",
       "Umbria": r"\b(montefalco|sagrantino|orvieto|umbria|torgiano)\b",
       "Sardegna": r"\b(cannonau|sardegna|gallura|carignano del sulcis)\b",
       "Emilia-Romagna": r"\b(lambrusco|romagna|emilia|albana|sangiovese di romagna)\b",
       "Champagne": r"\bchampagne\b", "Bordeaux": r"\b(bordeaux|pauillac|margaux|saint.emilion|pomerol|sauternes|pessac)\b",
       "Borgogna": r"\b(bourgogne|chablis|gevrey|meursault|puligny|vosne|nuits.saint|beaune|chambolle)\b"}
bad = []
for w in W:
    n = low(w)
    hits = [r for r, rx in REG.items() if re.search(rx, n)]
    if len(hits) == 1 and w["region"] != hits[0]:
        bad.append((hits[0], w))
print("\n## regione diversa dalla denominazione nel nome:", len(bad), collections.Counter((e, w["region"]) for e, w in bad).most_common(25))
for (e, r), c in collections.Counter((e, w["region"]) for e, w in bad).most_common(15):
    print(f"  [{e} -> {r}] es:", [w["name"][:70] for ee, w in bad if ee == e and w["region"] == r][:5])

# regione e nazione incoerenti
inc = [w for w in W if (w["region"] in ITALIAN_REGIONS and w["country"] != "Italia") or
       (w["region"] and w["region"] not in ITALIAN_REGIONS and w["country"] == "Italia")]
show("regione/nazione incoerenti", inc, 15)
# formato
fm = [w for w in W if re.search(r"\bmagnum|1[,.]5 ?l|150 ?cl", low(w)) and w["format_ml"] != 1500]
show("magnum non riconosciuto", fm, 10)
fm2 = [w for w in W if re.search(r"\b37[,.]?5 ?cl|375 ?ml|0[,.]375", low(w)) and w["format_ml"] != 375]
show("mezza bottiglia non riconosciuta", fm2, 10)
fm3 = [w for w in W if w["format_ml"] == 750 and re.search(r"\b(3 ?l|300 ?cl|jeroboam|6 ?l|imperiale|mathusalem|50 ?cl|500 ?ml|0[,.]5 ?l)\b", low(w))]
show("altri formati non riconosciuti", fm3, 10)
# vitigno nel nome ma non nei vitigni
GR = ["nebbiolo", "sangiovese", "barbera", "chardonnay", "pinot nero", "merlot", "cabernet sauvignon", "riesling", "vermentino", "aglianico", "primitivo", "syrah"]
gm = [w for w in W if any(re.search(r"\b" + g + r"\b", low(w)) and not any(g in strip_accents(x.lower()) for x in w["grapes"]) for g in GR)]
show("vitigno nel nome ma non nel filtro", gm, 10)
# non vini rimasti
nv = [w for w in W if re.search(r"\b(kit|confezione regalo|degustazione|box|set|cassetta|abbonamento|corso|evento|tour|gadget|libro|book|cofanetto|selezione|assortit)\w*", low(w))]
show("possibili non-bottiglie (box/kit)", nv, 15)
show("campione casuale", W, 30)
