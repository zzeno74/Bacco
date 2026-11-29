"""Negozi su Shopify: /products.json espone tutto il catalogo con prezzo e prezzo barrato."""
from __future__ import annotations

import logging
import re

from bs4 import BeautifulSoup

from ..http import Client
from ..models import Product
from ..normalize import enrich

log = logging.getLogger(__name__)

WINE_HINT = re.compile(r"(?i)vin|wine|spumant|champagne|prosecco|franciacorta|rosso|bianco|ros[eé]|bollicin|passito|magnum")
NOT_WINE = re.compile(r"(?i)gift ?card|buono regalo|carta regalo|grappa|whisk|gin\b|rum\b|vodka|amaro|birra|beer|olio|cioccolat|bicchier|calic|decanter|cavatappi|spedizione")


def is_shopify(client: Client, base: str) -> bool:
    data = client.json(f"{base}/products.json?limit=1")
    return isinstance(data, dict) and "products" in data


def crawl(client: Client, store: str, base: str, max_pages: int = 200) -> list[Product]:
    out: list[Product] = []
    for page in range(1, max_pages + 1):
        data = client.json(f"{base}/products.json?limit=250&page={page}")
        if not data or not data.get("products"):
            break
        for sp in data["products"]:
            p = from_shopify(sp, store, base)
            if p:
                out.append(p)
        log.info("%s: pagina %d, %d prodotti finora", store, page, len(out))
    return out


def from_shopify(sp: dict, store: str, base: str) -> Product | None:
    title = sp.get("title") or ""
    ptype = sp.get("product_type") or ""
    tags = sp.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]
    blob = f"{title} {ptype} {' '.join(tags)}"
    if NOT_WINE.search(f"{title} {ptype}") or not (WINE_HINT.search(blob) or ptype == ""):
        return None
    variants = sp.get("variants") or []
    if not variants:
        return None
    # Xtrawine marca così i prodotti non vendibili in Europa (archivio, prezzi senza IVA)
    if any(str(t).strip().lower() == "available_eu:boolean:false" for t in tags):
        return None
    # i prodotti non più in vendita restano nel feed ma la pagina rimanda alla home: li saltiamo
    variants = [x for x in variants if x.get("available", True)]
    if not variants:
        return None
    v = min(variants, key=lambda x: float(x.get("price") or 1e9))
    try:
        price = float(v.get("price"))
    except (TypeError, ValueError):
        return None
    cap = v.get("compare_at_price")
    list_price = float(cap) if cap not in (None, "", "0.00") else None
    imgs = sp.get("images") or []
    body = BeautifulSoup(sp.get("body_html") or "", "lxml").get_text(" ", strip=True)[:800]
    p = Product(
        store=store,
        url=f"{base}/products/{sp.get('handle')}",
        name=title.strip(),
        price=price,
        list_price=list_price if list_price and list_price > price else None,
        available=any(x.get("available", True) for x in variants),
        producer=sp.get("vendor"),
        image=imgs[0].get("src") if imgs else None,
        gtin=v.get("barcode") or None,
    )
    return enrich(p, f"{ptype} | {' | '.join(tags)} | {v.get('title', '')} | {body}")
