"""Vivino, non ufficiale.

Due usi:
1. come negozio: l'endpoint "explore" (usato dal sito stesso) restituisce i vini in vendita
   in Italia con prezzo, eventuale prezzo scontato e punteggio medio;
2. come fonte del punteggio: per una bottiglia trovata su un altro negozio si fa una
   ricerca per nome sulla pagina di ricerca di Vivino e si prende il primo risultato
   abbastanza simile.

NOTA: Vivino non documenta queste interfacce e può cambiarle. La struttura delle risposte
qui sotto è ricavata da progetti pubblici e va confermata alla prima esecuzione reale
(l'ambiente di sviluppo non può raggiungere vivino.com).
I risultati sono messi in cache (vedi db.py) per fare pochissime richieste.
"""
from __future__ import annotations

import json
import logging
import re
from urllib.parse import quote_plus

from bs4 import BeautifulSoup
from rapidfuzz import fuzz

from .http import Client
from .models import Product
from .normalize import enrich, match_key

log = logging.getLogger(__name__)

TYPE_IDS = {1: "rosso", 2: "bianco", 3: "bollicine", 4: "rosato", 7: "dolce", 24: "fortificato"}
BASE = "https://www.vivino.com"


def explore(client: Client, min_rating: float = 4.3, max_pages: int = 40) -> list[Product]:
    out: list[Product] = []
    for type_id in TYPE_IDS:
        for page in range(1, max_pages + 1):
            url = (
                f"{BASE}/api/explore/explore?country_code=IT&currency_code=EUR&language=it"
                f"&min_rating={min_rating}&order_by=discount_percent&order=desc"
                f"&price_range_min=0&price_range_max=2000&wine_type_ids[]={type_id}&page={page}"
            )
            data = client.json(url, delay=2.5, headers={"Accept": "application/json"})
            matches = ((data or {}).get("explore_vintage") or {}).get("matches") or []
            if not matches:
                break
            for m in matches:
                p = _from_match(m, type_id)
                if p:
                    out.append(p)
        log.info("vivino: tipo %s, %d prodotti finora", TYPE_IDS[type_id], len(out))
    return out


def _from_match(m: dict, type_id: int) -> Product | None:
    v = m.get("vintage") or {}
    w = v.get("wine") or {}
    price = m.get("price") or {}
    amount = price.get("amount")
    if not amount:
        return None
    if price.get("url") and not is_italian_offer(_abs(price.get("url"))):
        return None
    stats = v.get("statistics") or {}
    region = w.get("region") or {}
    country = (region.get("country") or {}).get("name")
    winery = (w.get("winery") or {}).get("name")
    year = v.get("year")
    img = (v.get("image") or {}).get("location")
    vurl = f"{BASE}/w/{w.get('id')}" + (f"?year={year}" if year else "")
    p = Product(
        store="vivino",
        url=_abs(price.get("url")) or vurl,
        name=f"{winery or ''} {w.get('name') or v.get('name') or ''} {year or ''}".strip(),
        price=float(amount),
        list_price=float(price["discounted_from"]) if price.get("discounted_from") else None,
        producer=winery,
        vintage=year if isinstance(year, int) else None,
        format_ml=((price.get("bottle_type") or {}).get("volume_ml")) or 750,
        wine_type=TYPE_IDS.get(w.get("type_id") or type_id),
        region=region.get("name"),
        country=country,
        image=("https:" + img) if img and img.startswith("//") else img,
        vivino_rating=stats.get("ratings_average") or stats.get("wine_ratings_average"),
        vivino_count=stats.get("ratings_count") or stats.get("wine_ratings_count"),
        vivino_url=vurl,
    )
    return enrich(p)


def _abs(u):
    if not u:
        return None
    if u.startswith("//"):
        return "https:" + u
    if u.startswith("/"):
        return BASE + u
    return u if u.startswith("http") else None


def fix_url(u: str | None) -> str | None:
    """Corregge i link Vivino salvati dalle prime scansioni.

    Le prime versioni costruivano https://www.vivino.com/wines/<id del vino>, ma /wines/ vuole l'id
    dell'annata, quindi la pagina non si apriva. Il formato giusto per l'id del vino è /w/<id>.
    I link forniti da Vivino stesso (http://www.vivino.com/wines/<id annata>) sono validi.
    """
    if not u:
        return u
    if u.startswith("https://www.vivino.com/wines/"):
        return "https://www.vivino.com/w/" + u[len("https://www.vivino.com/wines/"):]
    if u.startswith("http://"):
        return "https://" + u[len("http://"):]
    return u


def is_italian_offer(url: str | None) -> bool:
    """Le offerte "explore" possono rimandare a enoteche estere che non spediscono in Italia:
    teniamo solo quelle di negozi con dominio italiano. Le offerte "vivino.com/wines/..." sono del
    marketplace Vivino, spesso di venditori americani: dall'Italia non si comprano e il prezzo non
    compare sulla pagina, quindi non si usano."""
    from urllib.parse import urlparse
    host = urlparse(url or "").netloc.lower()
    return host.endswith(".it")


def _clean_query(p: Product) -> str:
    name = re.sub(r"(?i)\b(\d+[,.]?\d*\s*(cl|ml|lt?|litri))\b|magnum|astucciat\w*|cassa( di)? legno|confezione|in box", " ", p.name)
    if p.producer and p.producer.lower() not in name.lower():
        name = f"{p.producer} {name}"
    return re.sub(r"\s+", " ", name).strip()


BLOCKED = {"blocked": True}  # Vivino non ha risposto (es. 403): non va salvato come "non trovato"


def search_rating(client: Client, p: Product) -> dict | None:
    """Cerca la bottiglia su Vivino. Ritorna {rating, count, url, name} oppure None."""
    q = _clean_query(p)
    r = client.get(f"{BASE}/search/wines?q={quote_plus(q)}", delay=6.0)
    if r is None:
        return BLOCKED
    cands = _parse_search(r.text)
    best, best_score = None, 0
    target = match_key(p)
    for c in cands[:8]:
        s = fuzz.token_set_ratio(target, match_key(Product(store="", url="", name=c["name"])))
        if s > best_score:
            best, best_score = c, s
    if best and best_score >= 82 and best.get("rating"):
        best["score"] = best_score
        return best
    return None


def _parse_search(html: str) -> list[dict]:
    out = []
    # 1) stato JSON incorporato (se presente)
    m = re.search(r"data-preloaded-state=\"([^\"]+)\"", html) or re.search(r"window\.__PRELOADED_STATE__\s*=\s*({.*?});\s*</script>", html, re.S)
    if m:
        try:
            raw = m.group(1).replace("&quot;", '"').replace("&amp;", "&")
            state = json.loads(raw)
            for rec in _walk_vintages(state):
                out.append(rec)
        except ValueError:
            pass
    if out:
        return out
    # 2) markup delle schede risultato
    soup = BeautifulSoup(html, "lxml")
    for card in soup.select(".card.card-lg, .default-wine-card, .wine-card, [class*='wineCard']"):
        name_el = card.select_one(".wine-card__name, .header-smaller, [class*='wineInfo'] a, a[href*='/w/']")
        rating_el = card.select_one(".average__number, .wine-ratings__rating, [class*='averageValue']")
        count_el = card.select_one(".average__stars .text-micro, .wine-ratings__count, [class*='caption']")
        link = card.select_one("a[href*='/w/'], a[href*='/wines/']")
        if not name_el or not rating_el:
            continue
        producer_el = card.select_one(".wine-card__winery, [class*='winery']")
        name = f"{producer_el.get_text(' ', strip=True) if producer_el else ''} {name_el.get_text(' ', strip=True)}".strip()
        try:
            rating = float(rating_el.get_text(strip=True).replace(",", "."))
        except ValueError:
            continue
        cnt = re.sub(r"\D", "", count_el.get_text()) if count_el else ""
        href = link.get("href") if link else None
        out.append({"name": name, "rating": rating, "count": int(cnt) if cnt else None,
                    "url": (BASE + href) if href and href.startswith("/") else href})
    return out


def _walk_vintages(obj):
    stack = [obj]
    while stack:
        d = stack.pop()
        if isinstance(d, dict):
            if "statistics" in d and "wine" in d and isinstance(d["wine"], dict):
                w = d["wine"]
                st = d.get("statistics") or {}
                winery = (w.get("winery") or {}).get("name", "")
                yield {"name": f"{winery} {w.get('name', '')}".strip(),
                       "rating": st.get("ratings_average") or st.get("wine_ratings_average"),
                       "count": st.get("ratings_count") or st.get("wine_ratings_count"),
                       "url": f"{BASE}/w/{w.get('id')}"}
            stack.extend(d.values())
        elif isinstance(d, list):
            stack.extend(d)
