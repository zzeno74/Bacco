"""Riconoscimento di tipologia, vitigni, regione, nazione e formato dal testo del prodotto.

Le pagine dei negozi sono molto diverse tra loro: qui si usa il testo disponibile
(nome, descrizione, attributi, tag) per riempire i campi in modo uniforme.
I dati di Vivino, quando presenti, hanno la precedenza (vedi vivino.py).
"""
from __future__ import annotations

import re
import unicodedata

from .models import Product

TYPES = [  # testo senza accenti e minuscolo; l'ordine conta (la prima tipologia trovata vince)
    ("bollicine", r"\b(?:spumante|champagne|franciacorta|prosecco|cava|cremant|metodo classico|methode cap classique|cap classique|brut|pas dose|dosaggio zero|extra dry|sparkling|trentodoc|trento doc|alta langa|blanc de blancs|blanc de noirs?|frizzante|lambrusco|sekt|petillant|pet nat|col fondo|sur lie)\b"),
    ("fortificato", r"\b(?:porto|port wine|marsala|sherry|jerez|madeira|banyuls|maury)\b"),
    ("dolce", r"\b(?:passito|vin santo|vinsanto|moscato d.asti|sauternes|barsac|tokaji?|icewine|ice wine|eiswein|dolce|dessert|recioto|late harvest|vendemmia tardiva|beerenauslese|trockenbeerenauslese|brachetto|picolit|ramandolo)\b"),
    ("rosato", r"\b(?:rosato|rose|chiaretto|cerasuolo d.abruzzo|rosado|rosa di)\b"),
    ("bianco", r"\b(?:bianco|blanc|white|weiss|weisser|vermentino|chardonnay|sauvignon|riesling|pinot grigio|pinot gris|pinot bianco|gewurztraminer|traminer|fiano|greco|falanghina|verdicchio|soave|gavi|arneis|trebbiano|grillo|catarratto|carricante|timorasso|kerner|muller|friulano|ribolla|rebula|pecorino|passerina|chablis|sancerre|meursault|albarino|gruner|lugana|turbiana|vernaccia|erbaluce|nascetta|garganega|viognier|chenin|semillon|aligote|malvasia|nosiola|vitovska|coda di volpe|asprinio|biancolella|godello|verdejo|muscadet|vouvray|pouilly|furmint)\b"),
    ("rosso", r"\b(?:rosso|rouge|red|tinto|barolo|barbaresco|brunello|amarone|chianti|nebbiolo|sangiovese|primitivo|aglianico|montepulciano|nero d.avola|cabernet|merlot|syrah|shiraz|pinot nero|pinot noir|spatburgunder|barbera|dolcetto|lagrein|teroldego|sagrantino|negroamaro|cannonau|carignano|valpolicella|taurasi|malbec|tempranillo|rioja|ribera del duero|bordeaux|bourgogne rouge|grenache|garnacha|zinfandel|refosco|schiava|frappato|nerello|gaglioppo|ripasso|carmenere|ruche|grignolino|freisa|pelaverga|lacrima|gamay|beaujolais|pauillac|margaux|pomerol|saint.emilion|chateauneuf|cotes du rhone|gigondas|cote rotie|crozes|saint joseph|cornas|vosne|nuits|gevrey|pommard|volnay|chambolle|morellino|vino nobile|valtellina|sforzato|sfursat|gattinara|ghemme|lessona|boca|bramaterra|carema|cesanese|piedirosso|tintilia|bovale|nerello|perricone|corvina|ciliegiolo|mencia|pinotage|blaufrankisch|zweigelt|kadarka|sassicaia|tignanello|ornellaia|solaia|guidalberto|masseto|sebino rosso|anghelu ruju)\b"),
]

GRAPES = [
    "Nebbiolo", "Sangiovese", "Barbera", "Dolcetto", "Aglianico", "Primitivo", "Montepulciano",
    "Nero d'Avola", "Nerello Mascalese", "Negroamaro", "Cannonau", "Corvina", "Corvinone", "Rondinella",
    "Lagrein", "Teroldego", "Sagrantino", "Refosco", "Schiava", "Frappato", "Gaglioppo", "Freisa",
    "Grignolino", "Pelaverga", "Ruchè", "Lambrusco", "Cabernet Sauvignon", "Cabernet Franc", "Merlot",
    "Syrah", "Shiraz", "Pinot Nero", "Pinot Noir", "Grenache", "Garnacha", "Tempranillo", "Malbec",
    "Carmenère", "Zinfandel", "Petit Verdot", "Mourvèdre", "Gamay", "Chardonnay", "Sauvignon Blanc",
    "Sauvignon", "Riesling", "Pinot Grigio", "Pinot Gris", "Pinot Bianco", "Pinot Blanc",
    "Gewürztraminer", "Vermentino", "Fiano", "Greco", "Falanghina", "Verdicchio", "Garganega",
    "Cortese", "Arneis", "Trebbiano", "Grillo", "Catarratto", "Carricante", "Timorasso", "Kerner",
    "Müller-Thurgau", "Friulano", "Ribolla Gialla", "Pecorino", "Passerina", "Moscato", "Glera",
    "Malvasia", "Chenin Blanc", "Viognier", "Albariño", "Grüner Veltliner", "Sémillon", "Marsanne",
    "Roussanne", "Picolit", "Nosiola", "Erbaluce", "Vernaccia", "Turbiana", "Coda di Volpe",
]

GRAPE_ALIASES = {"Shiraz": "Syrah", "Pinot Noir": "Pinot Nero", "Pinot Gris": "Pinot Grigio",
                 "Pinot Blanc": "Pinot Bianco", "Garnacha": "Grenache", "Sauvignon": "Sauvignon Blanc"}

# denominazione/zona -> (regione, nazione)
APPELLATIONS = {
    "barolo": ("Piemonte", "Italia"), "barbaresco": ("Piemonte", "Italia"), "langhe": ("Piemonte", "Italia"),
    "roero": ("Piemonte", "Italia"), "gavi": ("Piemonte", "Italia"), "asti": ("Piemonte", "Italia"),
    "alba": ("Piemonte", "Italia"), "gattinara": ("Piemonte", "Italia"), "ghemme": ("Piemonte", "Italia"),
    "monferrato": ("Piemonte", "Italia"), "ruche": ("Piemonte", "Italia"), "ruchè": ("Piemonte", "Italia"), "grignolino": ("Piemonte", "Italia"), "freisa": ("Piemonte", "Italia"), "pelaverga": ("Piemonte", "Italia"), "timorasso": ("Piemonte", "Italia"), "boca": ("Piemonte", "Italia"), "lessona": ("Piemonte", "Italia"), "carema": ("Piemonte", "Italia"), "dogliani": ("Piemonte", "Italia"), "erbaluce": ("Piemonte", "Italia"), "brachetto": ("Piemonte", "Italia"),
    "brunello": ("Toscana", "Italia"), "montalcino": ("Toscana", "Italia"), "chianti": ("Toscana", "Italia"),
    "bolgheri": ("Toscana", "Italia"), "montepulciano": ("Toscana", "Italia"), "maremma": ("Toscana", "Italia"),
    "toscana": ("Toscana", "Italia"), "morellino": ("Toscana", "Italia"), "vernaccia": ("Toscana", "Italia"),
    "amarone": ("Veneto", "Italia"), "valpolicella": ("Veneto", "Italia"), "soave": ("Veneto", "Italia"),
    "prosecco": ("Veneto", "Italia"), "valdobbiadene": ("Veneto", "Italia"), "lugana": ("Lombardia", "Italia"),
    "franciacorta": ("Lombardia", "Italia"), "valtellina": ("Lombardia", "Italia"), "oltrepò": ("Lombardia", "Italia"),
    "sforzato": ("Lombardia", "Italia"), "trentodoc": ("Trentino-Alto Adige", "Italia"),
    "alto adige": ("Trentino-Alto Adige", "Italia"), "südtirol": ("Trentino-Alto Adige", "Italia"),
    "trentino": ("Trentino-Alto Adige", "Italia"), "collio": ("Friuli-Venezia Giulia", "Italia"),
    "friuli": ("Friuli-Venezia Giulia", "Italia"), "colli orientali": ("Friuli-Venezia Giulia", "Italia"),
    "etna": ("Sicilia", "Italia"), "sicilia": ("Sicilia", "Italia"), "marsala": ("Sicilia", "Italia"),
    "pantelleria": ("Sicilia", "Italia"), "vittoria": ("Sicilia", "Italia"), "taurasi": ("Campania", "Italia"),
    "greco di tufo": ("Campania", "Italia"), "irpinia": ("Campania", "Italia"), "campania": ("Campania", "Italia"),
    "fiano di avellino": ("Campania", "Italia"), "salento": ("Puglia", "Italia"), "manduria": ("Puglia", "Italia"),
    "puglia": ("Puglia", "Italia"), "castel del monte": ("Puglia", "Italia"), "abruzzo": ("Abruzzo", "Italia"),
    "verdicchio": ("Marche", "Italia"), "conero": ("Marche", "Italia"), "marche": ("Marche", "Italia"),
    "montefalco": ("Umbria", "Italia"), "umbria": ("Umbria", "Italia"), "orvieto": ("Umbria", "Italia"),
    "sardegna": ("Sardegna", "Italia"), "cannonau": ("Sardegna", "Italia"), "vermentino di gallura": ("Sardegna", "Italia"),
    "vulture": ("Basilicata", "Italia"), "cirò": ("Calabria", "Italia"), "calabria": ("Calabria", "Italia"),
    "lambrusco": ("Emilia-Romagna", "Italia"), "romagna": ("Emilia-Romagna", "Italia"), "emilia": ("Emilia-Romagna", "Italia"),
    "lazio": ("Lazio", "Italia"), "frascati": ("Lazio", "Italia"), "liguria": ("Liguria", "Italia"),
    "cinque terre": ("Liguria", "Italia"), "valle d'aosta": ("Valle d'Aosta", "Italia"), "molise": ("Molise", "Italia"),
    "champagne": ("Champagne", "Francia"), "bordeaux": ("Bordeaux", "Francia"), "pauillac": ("Bordeaux", "Francia"),
    "margaux": ("Bordeaux", "Francia"), "saint-émilion": ("Bordeaux", "Francia"), "pomerol": ("Bordeaux", "Francia"),
    "sauternes": ("Bordeaux", "Francia"), "bourgogne": ("Borgogna", "Francia"), "chablis": ("Borgogna", "Francia"),
    "côte de nuits": ("Borgogna", "Francia"), "beaujolais": ("Beaujolais", "Francia"),
    "châteauneuf": ("Rodano", "Francia"), "côtes du rhône": ("Rodano", "Francia"), "hermitage": ("Rodano", "Francia"),
    "alsace": ("Alsazia", "Francia"), "sancerre": ("Loira", "Francia"), "loire": ("Loira", "Francia"),
    "provence": ("Provenza", "Francia"), "rioja": ("Rioja", "Spagna"), "ribera del duero": ("Ribera del Duero", "Spagna"),
    "priorat": ("Catalogna", "Spagna"), "cava": ("Catalogna", "Spagna"), "jerez": ("Andalusia", "Spagna"),
    "rías baixas": ("Galizia", "Spagna"), "douro": ("Douro", "Portogallo"), "porto": ("Douro", "Portogallo"),
    "mosel": ("Mosella", "Germania"), "rheingau": ("Rheingau", "Germania"), "pfalz": ("Pfalz", "Germania"),
    "wachau": ("Wachau", "Austria"), "tokaj": ("Tokaj", "Ungheria"), "napa": ("California", "Stati Uniti"),
    "sonoma": ("California", "Stati Uniti"), "california": ("California", "Stati Uniti"), "oregon": ("Oregon", "Stati Uniti"),
    "mendoza": ("Mendoza", "Argentina"), "barossa": ("South Australia", "Australia"), "marlborough": ("Marlborough", "Nuova Zelanda"),
    "stellenbosch": ("Stellenbosch", "Sudafrica"), "maipo": ("Valle del Maipo", "Cile"), "colchagua": ("Colchagua", "Cile"),
}

# altre denominazioni e comuni (aggiunti dopo il controllo a tappeto del catalogo)
_MORE = {
    "Marche": "morro d'alba|lacrima di morro|rosso piceno|piceno|offida|falerio|castelli di jesi|matelica|serrapetrona|bianchello",
    "Abruzzo": "terre di chieti|colline teramane|colline pescaresi|trebbiano d'abruzzo|montepulciano d'abruzzo|cerasuolo d'abruzzo",
    "Campania": "benevento|campi flegrei|sannio|beneventano|vesuvio|lacryma christi|taburno|falerno|costa d'amalfi|ischia|cilento|aglianico del taburno|greco di tufo|fiano di avellino",
    "Puglia": "gioia del colle|salice salentino|salentino|tarantino|murgia|brindisi|primitivo di manduria|nardo",
    "Sardegna": "alghero|carignano del sulcis|sulcis|vermentino di sardegna|isola dei nuraghi|mandrolisai|vernaccia di oristano|nuragus|monica di sardegna",
    "Sicilia": "terre siciliane|nero d'avola|faro|noto|menfi|cerasuolo di vittoria|eloro|contea di sclafani",
    "Trentino-Alto Adige": "trento|lagrein|teroldego|bozen|bolzano|terlan|terlano|tramin|termeno|caldaro|kaltern|eisacktal|valle isarco|vinschgau|santa maddalena|st. magdalener|marzemino|nosiola|vigneti delle dolomiti|dolomiti",
    "Friuli-Venezia Giulia": "venezia giulia|friuli colli orientali|isonzo|carso|grave|ramandolo|picolit|vitovska|schioppettino|pignolo",
    "Veneto": "bardolino|custoza|recioto|colli euganei|colli berici|breganze|piave|lessini|durello|conegliano|asolo|cartizze|veronese|garganega|trevenezie|delle venezie",
    "Lombardia": "oltrepo pavese|provincia di pavia|valtenesi|sfursat|grumello|sassella|inferno|valgella|terre lariane|curtefranca|buttafuoco|sangue di giuda",
    "Toscana": "vino nobile|montecucco|carmignano|san gimignano|suvereto|val di cornia|cortona|colli senesi|rufina|costa toscana|toscano|scansano|chianti classico",
    "Umbria": "torgiano|colli martani|todi|trasimeno",
    "Lazio": "cesanese|est! est!!|est est est|cerveteri|castelli romani|atina",
    "Emilia-Romagna": "albana|colli piacentini|gutturnio|colli bolognesi|pignoletto|sorbara|grasparossa|salamino|reggiano|modena|ortrugo",
    "Piemonte": "d'alba|nizza docg|alta langa|gavi di gavi|caluso|canavese|colli tortonesi|bramaterra|fara|sizzano|coste della sesia|alto piemonte|asti spumante|moscato d'asti|loazzolo|ovada|verduno|serralunga|la morra|castiglione falletto|monforte|neive|treiso|novello|diano d'alba|valli ossolane",
    "Liguria": "riviera ligure|colli di luni|rossese|dolceacqua|pigato|ormeasco",
    "Valle d'Aosta": "vallee d'aoste|valle d aosta|petite arvine|fumin|torrette|morgex",
    "Calabria": "ciro rosso|ciro bianco|ciro rosato|ciro classico|ciro doc|greco di bianco|savuto|scavigna|gaglioppo",
    "Basilicata": "aglianico del vulture|matera",
    "Molise": "tintilia|biferno",
    "Borgogna": "beaune|cote de beaune|cote de nuits|hautes cotes|puligny|chassagne|montrachet|meursault|vosne|nuits saint georges|nuits st georges|gevrey|chambertin|chambolle|musigny|volnay|pommard|savigny|santenay|marsannay|corton|morey saint denis|aloxe|vougeot|monthelie|auxey|saint aubin|saint romain|rully|mercurey|givry|montagny|maconnais|macon|pouilly fuisse|vire clesse|saint veran|aligote|bourgogne",
    "Rodano": "saint joseph|crozes|hermitage|cote rotie|condrieu|cornas|saint peray|gigondas|vacqueyras|chateauneuf|lirac|tavel|rasteau|ventoux|cotes du rhone|costieres de nimes",
    "Bordeaux": "saint julien|saint estephe|pessac|leognan|graves|medoc|haut medoc|listrac|moulis|puisseguin|lalande de pomerol|fronsac|entre deux mers|barsac|cotes de bourg|blaye|castillon",
    "Loira": "vouvray|muscadet|chinon|saumur|pouilly fume|menetou|quincy|reuilly|anjou|savennieres|bourgueil|montlouis|touraine",
    "Champagne": "coteaux champenois|avize|cramant|le mesnil|ay|bouzy|ambonnay|verzenay|mareuil",
    "Alsazia": "alsace|elsass",
    "Jura": "jura|arbois|chateau chalon|vin jaune",
    "Sud-Ovest": "cahors|madiran|jurancon|gaillac|bergerac|irouleguy",
    "Linguadoca-Rossiglione": "languedoc|roussillon|pic saint loup|minervois|corbieres|faugeres|banyuls|collioure|limoux",
    "Provenza": "provence|bandol|cassis|palette|bellet",
    "Beaujolais": "beaujolais|morgon|fleurie|moulin a vent|julienas|chenas|brouilly|chiroubles|regnie|saint amour",
}
_MORE_COUNTRY = {"Borgogna": "Francia", "Rodano": "Francia", "Bordeaux": "Francia", "Loira": "Francia", "Champagne": "Francia",
                 "Alsazia": "Francia", "Jura": "Francia", "Sud-Ovest": "Francia", "Linguadoca-Rossiglione": "Francia",
                 "Provenza": "Francia", "Beaujolais": "Francia"}
for _reg, _keys in _MORE.items():
    for _k in _keys.split("|"):
        APPELLATIONS.setdefault(_k, (_reg, _MORE_COUNTRY.get(_reg, "Italia")))
# anche il nome della regione stesso ("Borgogna (Francia)", "Rodano", "Mosella" ...)
for _r, _c in list(APPELLATIONS.values()):
    APPELLATIONS.setdefault(_r.lower(), (_r, _c))
APPELLATIONS.update({"burgundy": ("Borgogna", "Francia"), "rhone": ("Rodano", "Francia"), "loira": ("Loira", "Francia"),
                     "linguadoca": ("Linguadoca-Rossiglione", "Francia"), "mosella": ("Mosella", "Germania")})
# "ay" e simili sono troppo corti per essere cercati da soli
for _k in ("alba", "ciro", "cirò", "nizza", "ay", "faro", "fara", "grave", "noto", "todi", "inferno", "palette", "cassis", "graves", "novello", "matera", "atina"):
    APPELLATIONS.pop(_k, None)

COUNTRIES = {
    "italia": "Italia", "italy": "Italia", "francia": "Francia", "france": "Francia", "spagna": "Spagna",
    "spain": "Spagna", "españa": "Spagna", "portogallo": "Portogallo", "portugal": "Portogallo",
    "germania": "Germania", "germany": "Germania", "deutschland": "Germania", "austria": "Austria",
    "stati uniti": "Stati Uniti", "usa": "Stati Uniti", "united states": "Stati Uniti", "argentina": "Argentina",
    "cile": "Cile", "chile": "Cile", "australia": "Australia", "nuova zelanda": "Nuova Zelanda",
    "new zealand": "Nuova Zelanda", "sudafrica": "Sudafrica", "south africa": "Sudafrica",
    "ungheria": "Ungheria", "hungary": "Ungheria", "slovenia": "Slovenia", "grecia": "Grecia", "libano": "Libano",
}

COUNTRY_ALIASES = {"Stati Uniti d'America": "Stati Uniti", "USA": "Stati Uniti", "Italy": "Italia", "France": "Francia"}

ITALIAN_REGIONS = ["Piemonte", "Valle d'Aosta", "Lombardia", "Trentino-Alto Adige", "Veneto",
                   "Friuli-Venezia Giulia", "Liguria", "Emilia-Romagna", "Toscana", "Umbria", "Marche",
                   "Lazio", "Abruzzo", "Molise", "Campania", "Puglia", "Basilicata", "Calabria",
                   "Sicilia", "Sardegna"]

FORMATS = [  # (regex, ml)
    (r"\bmagnum\b|1[,.]5\s*l(?:t|itri)?\b|150\s*cl\b|1500\s*ml", 1500),
    (r"jeroboam|\b3\s*l(?:t|itri)?\b|300\s*cl\b|doppio magnum", 3000),
    (r"\b6\s*l(?:t|itri)?\b|matusalem|mathusalem|methuselah|imperiale", 6000),
    (r"\b0[,.]375\s*l|37[,.]5\s*cl|375\s*ml|mezza bottiglia|demi", 375),
    (r"\b0[,.]5\s*l(?:t)?\b|50\s*cl\b|500\s*ml", 500),
    (r"\b1\s*l(?:t|itro)?\b|100\s*cl\b", 1000),
    (r"\b0[,.]75\s*l|75\s*cl\b|750\s*ml", 750),
]

FORMAT_LABELS = {375: "Mezza (0,375 L)", 500: "0,5 L", 750: "Bottiglia (0,75 L)", 1000: "1 L",
                 1500: "Magnum (1,5 L)", 3000: "Jeroboam (3 L)", 6000: "6 L"}


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


_EXPLICIT_WHITE = re.compile(r"\b(?:bianco|blanc|white|weiss|weisswein)\b")


def detect_type(text: str) -> str | None:
    t = strip_accents(text.lower()).replace("’", "'")
    t = re.sub(r"\bbianco (?=angelo\b)", "", t)  # cantina "Bianco Angelo": non è un bianco
    t = re.sub(r"\bvinificato in bianco\b", "", t)
    t = re.sub(r"\bcabernet sauvignon\b", "cabernet", t)
    hits = [name for name, rx in TYPES if re.search(rx, t)]
    if not hits:
        return None
    # un rosso che cita anche un'uva bianca (blend, "Malvasia Primitivo") resta rosso,
    # a meno che il nome dica esplicitamente bianco
    if hits[0] == "bianco" and "rosso" in hits and not _EXPLICIT_WHITE.search(t):
        return "rosso"
    return hits[0]


# denominazioni che implicano il vitigno principale
APPELLATION_GRAPES = {
    "barolo": "Nebbiolo", "barbaresco": "Nebbiolo", "gattinara": "Nebbiolo", "ghemme": "Nebbiolo",
    "valtellina": "Nebbiolo", "sforzato": "Nebbiolo", "roero rosso": "Nebbiolo",
    "brunello": "Sangiovese", "rosso di montalcino": "Sangiovese", "chianti": "Sangiovese",
    "vino nobile": "Sangiovese", "morellino": "Sangiovese", "amarone": "Corvina", "valpolicella": "Corvina",
    "taurasi": "Aglianico", "aglianico": "Aglianico", "greco di tufo": "Greco", "fiano": "Fiano",
    "soave": "Garganega", "gavi": "Cortese", "lugana": "Turbiana", "prosecco": "Glera",
    "montefalco sagrantino": "Sagrantino", "cannonau": "Cannonau", "etna rosso": "Nerello Mascalese",
    "etna bianco": "Carricante", "chablis": "Chardonnay", "sancerre": "Sauvignon Blanc",
    "verdicchio": "Verdicchio", "primitivo": "Primitivo", "montepulciano d'abruzzo": "Montepulciano",
    "cerasuolo di vittoria": "Nero d'Avola",
}


def detect_grapes(text: str) -> list[str]:
    t = strip_accents(text.lower()).replace("-", " ").replace("’", "'")
    found = []
    for g in GRAPES:
        if re.search(r"\b" + re.escape(strip_accents(g.lower()).replace("-", " ")) + r"\b", t):
            g2 = GRAPE_ALIASES.get(g, g)
            if g2 not in found:
                found.append(g2)
    if not found:
        low = text.lower()
        for k, g in APPELLATION_GRAPES.items():
            if k in low:
                found.append(g)
                break
    return found


_APP_SORTED = None


def _norm(text: str) -> str:
    t = strip_accents(text.lower()).replace("’", "'").replace("`", "'")
    return re.sub(r"[-_/]", " ", t)


def region_country(region: str | None) -> str | None:
    if not region:
        return None
    if region in ITALIAN_REGIONS:
        return "Italia"
    return next((c for r, c in APPELLATIONS.values() if r == region), None)


def detect_region_country(text: str) -> tuple[str | None, str | None]:
    global _APP_SORTED
    t = _norm(text)
    for r in ITALIAN_REGIONS:
        # confini di parola: "Marchesi di Barolo" non è Marche
        if re.search(r"\b" + re.escape(_norm(r)) + r"\b", t):
            return r, "Italia"
    if _APP_SORTED is None:
        _APP_SORTED = [(re.compile(r"\b" + re.escape(_norm(k)) + r"\b"), v) for k, v in sorted(APPELLATIONS.items(), key=lambda kv: len(kv[0]), reverse=True)]
    for rx, v in _APP_SORTED:
        if rx.search(t):
            return v
    for k, v in COUNTRIES.items():
        if re.search(r"\b" + re.escape(_norm(k)) + r"\b", t):
            return None, v
    return None, None


def detect_format(text: str) -> int | None:
    t = text.lower()
    for rx, ml in FORMATS:
        if re.search(rx, t):
            return ml
    return None


def detect_vintage(text: str) -> int | None:
    m = re.findall(r"\b(19[5-9]\d|20[0-3]\d)\b", text)
    return int(m[-1]) if m else None


def _field(text: str, rx: str) -> str:
    """Valore di un attributo strutturato ("Regione: Toscana" -> "Toscana")."""
    m = re.search(r"(?i)(?:^|\|)\s*(?:" + rx + r")\w*\s*:?\s*([^|]{1,120})", text)
    return m.group(1) if m else ""


def enrich(p: Product, extra_text: str = "", free_text: str = "") -> Product:
    """Completa i campi mancanti: prima il nome, poi gli attributi strutturati, infine le descrizioni."""
    text = f"{p.name} {extra_text} {free_text}"
    if not p.wine_type:
        p.wine_type = (detect_type(p.name) or detect_type(_field(extra_text, "tipologia|colore"))
                       or detect_type(extra_text) or detect_type(free_text))
    if not p.grapes:
        p.grapes = (detect_grapes(p.name) or detect_grapes(_field(extra_text, "vitign|uvaggio|grape"))[:4]
                    or detect_grapes(extra_text)[:3] or detect_grapes(free_text)[:2])
    if not p.region or not p.country:
        r, c = detect_region_country(p.name)
        if not r:
            for src in (_field(extra_text, "regione|region"), _field(extra_text, "denominazione"),
                        _field(extra_text, "nazione|paese|country"), extra_text, free_text):
                r2, c2 = detect_region_country(src) if src else (None, None)
                if r2 and c and region_country(r2) not in (None, c):
                    continue  # il nome dice "Germania", la pagina "Piemonte": vale il nome
                if r2 or (c2 and not c):
                    r, c = r2, c or c2
                if r:
                    break
        p.region = p.region or r
        p.country = p.country or c
    if not p.format_ml:
        fm = re.search(r"(?i)formato[^|]{0,30}", extra_text)
        p.format_ml = detect_format(p.name) or (detect_format(fm.group(0)) if fm else None) or 750
    if not p.vintage:
        p.vintage = detect_vintage(p.name)
    if not p.critics:
        p.critics = detect_critics(text)
    return p


_STOP = {"vino", "wine", "doc", "docg", "igt", "igp", "aoc", "dop", "cl", "ml", "lt", "l", "bottiglia",
         "magnum", "astucciato", "cassa", "legno", "box", "gift", "con", "in", "di", "del", "della", "la",
         "il", "le", "lo", "e", "the", "and", "de", "du", "rosso", "bianco", "75cl", "0", "75", "150", "1",
         "5", "astuccio", "confezione"}


def match_key(p: Product) -> str:
    """Chiave approssimata per riconoscere la stessa bottiglia su negozi diversi.

    Usata come pre-raggruppamento; matching.py rifinisce con similarità testuale.
    """
    base = strip_accents(f"{p.producer or ''} {p.name}".lower())
    base = re.sub(r"\b(19|20)\d\d\b", " ", base)
    base = re.sub(r"[^a-z0-9 ]", " ", base)
    toks = sorted({w for w in base.split() if w not in _STOP and len(w) > 1})
    return " ".join(toks)


# Punteggi della critica come li stampano i negozi (es. "Wine Spectator 94", "WS: 94/100", "JS 95").
CRITICS = [  # (nome, nomi estesi senza distinzione maiuscole, sigle solo maiuscole)
    ("Wine Spectator", r"wine\s*spectator", r"WS"),
    ("James Suckling", r"james\s*suckling|suckling", r"JS"),
    ("Robert Parker", r"robert\s*parker|rober\s*parker|wine\s*advocate|parker", r"RP|WA"),
    ("Wine Enthusiast", r"wine\s*enthusiast", r"WE"),
    ("Decanter", r"decanter", r"DEC"),
    ("Antonio Galloni", r"antonio\s*galloni|galloni|vinous", r"AG"),
    ("Jancis Robinson", r"jancis\s*robinson", r"JR"),
    ("Luca Maroni", r"luca\s*maroni", r"LM"),
    ("Doctor Wine", r"doctor\s*wine", r"DW"),
]
_SCORE = r"[\s:\-–]*(?:punti\s*|points?\s*|pt\.?\s*)?(\d{2,3}(?:[.,]5)?)(?!\d)(?:\s*(?:/|su)\s*100)?"
GUIDES = [  # guide italiane con simboli
    ("Gambero Rosso", r"(tre|3|due|2)\s*bicchieri", lambda m: 3 if m.group(1) in ("tre", "3") else 2, 3),
    ("Bibenda", r"(cinque|5|quattro|4)\s*grappoli", lambda m: 5 if m.group(1) in ("cinque", "5") else 4, 5),
    ("Veronelli", r"(tre|3)\s*stelle\s*(oro|veronelli)", lambda m: 3, 3),
]


def detect_critics(text: str) -> dict:
    out: dict = {}
    if not text:
        return out
    for name, long_rx, abbr_rx in CRITICS:
        pats = [re.compile(r"(?i)\b(?:" + long_rx + r")" + _SCORE),
                re.compile(r"\b(?:" + abbr_rx + r")" + _SCORE),
                # punteggio prima del nome: "90+ James Suckling", "93 points from James Suckling", "95 Parker points"
                re.compile(r"(?i)(?<![\d.,])(\d{2,3})\+?\s*(?:/\s*100\s*)?(?:points?|punti|pts?\.?)?\s*(?:from|da|di|by|by\s+the)?\s*(?:" + long_rx + r")\b")]
        for pat in pats:
            for m in pat.finditer(text):
                v = float(m.group(1).replace(",", "."))
                if 80 <= v <= 100:
                    v = v if v % 1 else int(v)
                    out[name] = max(out.get(name, 0), v)
    low = text.lower()
    for name, rx, fn, mx in GUIDES:
        m = re.search(rx, low)
        if m:
            out[name] = f"{fn(m)}/{mx}"
    return out


NOT_WINE = re.compile(
    r"(?i)\b(grappa|whisk(e)?y|gin|rum|rhum|vodka|tequila|mezcal|cognac|armagnac|brandy|calvados|amaro|liquore|"
    r"limoncello|sambuca|vermouth|bitter|birra|beer|cidre|sidro|tonic|ginger beer|soft drink|acqua|water|"
    r"olio|aceto|cioccolat\w*|panettone|bicchier\w*|calic[ei]|decanter|cavatappi|gift ?card|buono regalo|carta regalo|pomodor\w*|passata|sugo|pelati|\d+\s?gr|mistr[aà]|anice|salsa|liqueur|liquor|condimento|spritz|sangria|bag in box|zero alcol|analcolic\w*|alcohol free|dealcolizzat\w*|wine box|kit|degustazione|da [2-9] bottiglie|[2-9] bottiglie|box|\(?\d\s?bt\)?)\b"
)


# "Barolo 2019 + Barbera 2021": confezioni di più vini (ma "Erste + Neue" è una cantina)
_BUNDLE = re.compile(r"(?:19|20)\d\d\b.*\s\+\s.*\b(?:19|20)\d\d|\b(?:doc|docg|igt)\b.*\s\+\s.*\b(?:doc|docg|igt)\b", re.I)


def is_wine(p) -> bool:
    """Esclude distillati, bibite e accessori che alcuni negozi vendono insieme al vino.
    Porto, Marsala, Sherry e Madeira restano: sono vini fortificati."""
    return not NOT_WINE.search(p.name or "") and not _BUNDLE.search(p.name or "")


def reclassify(p: Product) -> Product:
    """Ricalcola tipologia e regione dal nome con le regole attuali (l'archivio conserva quelle vecchie)."""
    t = detect_type(p.name)
    if t:
        p.wine_type = t
    if p.country in COUNTRY_ALIASES:
        p.country = COUNTRY_ALIASES[p.country]
    if p.region and p.region not in ITALIAN_REGIONS and region_country(p.region) is None:
        r0, _ = detect_region_country(p.region)  # nomi di Vivino, es. "Südtirol - Alto Adige"
        if r0:
            p.region = r0
    r, c = detect_region_country(p.name)
    if r:
        p.region, p.country = r, c
    elif c:
        p.country = c
        if region_country(p.region) not in (None, c):
            p.region = None
    elif p.region == "Marche" and "marches" in p.name.lower():
        p.region = None  # "Marchesi di ..." letto come Marche dalle regole vecchie
    if p.region and region_country(p.region) and p.country != region_country(p.region):
        if not c:
            p.country = region_country(p.region)
    g = detect_grapes(p.name)
    if g and (not p.grapes or len(p.grapes) > 4 or not set(g) & set(p.grapes)):
        p.grapes = g
    elif len(p.grapes) > 6:
        p.grapes = []  # elenco di vitigni preso da un menu della pagina (versioni vecchie del lettore)
    return p
