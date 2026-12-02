"""Riconoscimento delle offerte e costruzione del dataset per il portale."""
from __future__ import annotations

import statistics

from .db import DB
from .matching import group_products
from .models import Product
from .normalize import FORMAT_LABELS, is_wine, reclassify
from .shipping import order_total
from .vivino import fix_url


def offer_reason(p: Product, db: DB | None, min_discount: float) -> str | None:
    """Ritorna il motivo per cui il prezzo è un'offerta, oppure None."""
    d = p.discount_pct
    if d is not None and d >= min_discount:
        return f"-{d:.0f}% sul prezzo barrato"
    if db is not None and p.price:
        hist = [pr for _, pr in db.price_history(p.store, p.url, 60)][:-1]
        if len(hist) >= 5:
            med = statistics.median(hist)
            if med and p.price <= med * (1 - min_discount / 100):
                return f"-{(1 - p.price / med) * 100:.0f}% rispetto al prezzo abituale ({med:.2f} €)"
    return None


def build(products: list[Product], stores_cfg: dict, settings: dict, db: DB | None = None) -> dict:
    bottles = settings.get("bottles_per_order", 6)
    min_rating = settings.get("min_rating", 4.3)
    min_discount = settings.get("min_discount", 15)

    # solo bottiglie acquistabili: i prodotti non disponibili (es. annate in archivio) hanno spesso
    # prezzi vecchi o senza IVA e la loro pagina non si apre
    groups = group_products([reclassify(p) for p in products if p.price and p.available and is_wine(p)])
    wines, offers = [], []
    for g in groups:
        rated = [p for p in g if p.vivino_rating]
        best_rated = max(rated, key=lambda p: (p.vivino_count or 0)) if rated else None
        ref = best_rated or g[0]
        first = lambda attr: next((getattr(p, attr) for p in g if getattr(p, attr)), None)  # noqa: E731
        grapes = []
        for p in g:
            for x in p.grapes:
                if x not in grapes:
                    grapes.append(x)
        critics: dict = {}
        for p in g:
            for k, v in (p.critics or {}).items():
                if k not in critics or (isinstance(v, (int, float)) and isinstance(critics[k], (int, float)) and v > critics[k]):
                    critics[k] = v
        w = {
            "id": f"{ref.store}:{ref.url}",
            "critics": critics,
            "name": ref.name,
            "producer": first("producer"),
            "vintage": first("vintage"),
            "type": (best_rated.wine_type if best_rated and best_rated.wine_type else first("wine_type")),
            "grapes": grapes,
            "region": (best_rated.region if best_rated and best_rated.region else first("region")),
            "country": (best_rated.country if best_rated and best_rated.country else first("country")),
            "format_ml": ref.format_ml or 750,
            "format": FORMAT_LABELS.get(ref.format_ml or 750, f"{(ref.format_ml or 750) / 1000:g} L"),
            "image": first("image"),
            "rating": best_rated.vivino_rating if best_rated else None,
            "rating_count": best_rated.vivino_count if best_rated else None,
            "vivino_url": fix_url(best_rated.vivino_url) if best_rated else None,
            "sellers": [],
        }
        for p in sorted(g, key=lambda x: x.price):
            rule = (stores_cfg.get(p.store) or {}).get("shipping") or {}
            reason = offer_reason(p, db, min_discount)
            s = {
                "store": p.store,
                "store_name": (stores_cfg.get(p.store) or {}).get("name", p.store),
                "url": fix_url(p.url) if p.store == "vivino" else p.url,
                "price": p.price,
                "list_price": p.list_price,
                "discount_pct": p.discount_pct,
                "available": p.available,
                "offer": reason,
                "order": order_total(rule, p.price, bottles),
                "single": order_total(rule, p.price, 1),
                "shipping_note": rule.get("note"),
                "checked": getattr(p, "checked", None),
            }
            w["sellers"].append(s)
        w["sellers"].sort(key=lambda s: (not s["available"], s["order"]["per_bottle"]))
        w["best"] = w["sellers"][0]["store"] if w["sellers"] else None
        w["min_price"] = min(s["price"] for s in w["sellers"])
        wines.append(w)
        if w["rating"] and w["rating"] >= min_rating:
            for s in w["sellers"]:
                if s["offer"] and s["available"]:
                    offers.append({"wine_id": w["id"], "store": s["store"], "url": s["url"], "price": s["price"]})
    wines.sort(key=lambda w: (-(w["rating"] or 0), w["min_price"]))
    return {"wines": wines, "offers": offers}
