"""Estrazione generica dei dati prodotto da una pagina HTML.

Usa, in ordine: dati strutturati JSON-LD (schema.org Product), meta tag Open Graph /
product, e infine euristiche sul markup per il prezzo barrato.
"""
from __future__ import annotations

import json
import re

from bs4 import BeautifulSoup

from .models import Product
from .normalize import detect_critics, enrich


def parse_price(v) -> float | None:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("\xa0", " ")
    s = re.sub(r"[^\d,.\-]", "", s)
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _iter_jsonld(soup: BeautifulSoup):
    for tag in soup.find_all("script", type=lambda t: t and "ld+json" in t):
        raw = tag.string or tag.get_text() or ""
        try:
            data = json.loads(raw.strip())
        except ValueError:
            # alcuni siti mettono JSON non valido (virgole finali, a capo)
            try:
                data = json.loads(re.sub(r",\s*([}\]])", r"\1", raw.strip()))
            except ValueError:
                continue
        stack = [data]
        while stack:
            d = stack.pop()
            if isinstance(d, list):
                stack.extend(d)
            elif isinstance(d, dict):
                if "@graph" in d:
                    stack.extend(d["@graph"] if isinstance(d["@graph"], list) else [d["@graph"]])
                yield d


def _is_product(d: dict) -> bool:
    t = d.get("@type")
    types = t if isinstance(t, list) else [t]
    return any(str(x).lower() in ("product", "productgroup") for x in types)


_OLD_PRICE_SEL = (
    "del, s, .old-price, .price-old, .price--old, .regular-price, .was-price, .compare-at, "
    ".price--compare, .price__compare, .original-price, .price-before, .list-price, "
    "[class*='old-price'], [class*='OldPrice'], [class*='strike'], [class*='compare'], "
    "[data-price-type='oldPrice']"
)


def extract_product(html: str, url: str, store: str) -> Product | None:
    soup = BeautifulSoup(html, "lxml")
    prod = next((d for d in _iter_jsonld(soup) if _is_product(d)), None)

    name = price = list_price = image = brand = gtin = None
    available = True
    extra = []

    if prod:
        name = prod.get("name")
        b = prod.get("brand")
        brand = b.get("name") if isinstance(b, dict) else b
        img = prod.get("image")
        image = img[0] if isinstance(img, list) and img else (img.get("url") if isinstance(img, dict) else img)
        gtin = prod.get("gtin13") or prod.get("gtin") or prod.get("gtin8")
        offers = prod.get("offers")
        variants = prod.get("hasVariant")
        if not offers and isinstance(variants, list) and variants and isinstance(variants[0], dict):
            offers = variants[0].get("offers")
        if isinstance(offers, list):
            offers = offers[0] if offers else None
        if isinstance(offers, dict):
            if offers.get("@type") == "AggregateOffer":
                price = parse_price(offers.get("lowPrice") or offers.get("price"))
            else:
                price = parse_price(offers.get("price"))
                spec = offers.get("priceSpecification")
                specs = spec if isinstance(spec, list) else [spec] if spec else []
                for sp in specs:
                    if isinstance(sp, dict) and "StrikethroughPrice" in str(sp.get("priceType", "")):
                        list_price = parse_price(sp.get("price"))
                    elif isinstance(sp, dict) and price is None:
                        price = parse_price(sp.get("price"))
            av = str(offers.get("availability", ""))
            available = not any(x in av for x in ("OutOfStock", "SoldOut", "Discontinued"))
        for prop in prod.get("additionalProperty") or []:
            if isinstance(prop, dict):
                extra.append(f"{prop.get('name', '')}: {prop.get('value', '')}")
        for k in ("description", "category", "countryOfOrigin"):
            v = prod.get(k)
            if isinstance(v, str):
                extra.append(v[:600])

    if not name:
        og = soup.find("meta", property="og:title")
        name = og["content"] if og and og.get("content") else (soup.title.string if soup.title else None)
    if price is None:
        for prop in ("product:price:amount", "og:price:amount"):
            m = soup.find("meta", property=prop)
            if m and m.get("content"):
                price = parse_price(m["content"])
                break
    if not image:
        m = soup.find("meta", property="og:image")
        image = m["content"] if m and m.get("content") else None

    if list_price is None and price:
        for el in soup.select(_OLD_PRICE_SEL)[:12]:
            v = parse_price(el.get_text(" ", strip=True))
            if v and price < v < price * 4:
                list_price = v
                break

    if not name or price is None:
        return None

    # tabelle di attributi ("Vitigno", "Regione", "Formato" ...) spesso presenti in pagina
    for row in soup.select("tr, li, dl div, dl")[:400]:
        if row.find_parent(["nav", "header", "footer"]) or (row.name == "li" and row.find("a")):
            continue  # menu e link di navigazione: non sono attributi del prodotto
        txt = row.get_text(" ", strip=True)
        if row.name == "li" and ":" not in txt:
            continue
        if 3 < len(txt) < 140 and re.match(
            r"(?i)(vitign|uvaggio|grape|regione|region|nazione|paese|country|denominazione|formato|tipologia|colore|annata)",
            txt,
        ):
            extra.append(txt)

    name = re.split(r"\s+[|–]\s+", name.strip())[0]  # toglie " | Nome negozio" dal titolo
    p = Product(store=store, url=url, name=name.strip(), price=price, list_price=list_price,
                available=available, producer=brand, image=image, gtin=str(gtin) if gtin else None)
    p = enrich(p, " | ".join(extra))
    # riquadri premi/punteggi della pagina (solo quelli, per non prendere i voti di altri vini consigliati)
    award_txt = " | ".join(el.get_text(" ", strip=True)[:300] for el in soup.select(
        "[class*='award'], [class*='Award'], [class*='premi'], [class*='critic'], [class*='score'], "
        "[class*='punteggi'], [class*='riconosciment'], [class*='rating'], [class*='badge'], "
        "[class*='aw-'], [class*='premi'], .sr-only, [class*='sr-only']")[:60])
    for k, v in detect_critics(award_txt).items():
        p.critics.setdefault(k, v)
    return p
