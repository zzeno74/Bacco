"""Negozi generici: URL prodotto dalla sitemap, dati dalla pagina (JSON-LD)."""
from __future__ import annotations

import gzip
import logging
import re

from ..extract import extract_product
from ..http import Client
from ..models import Product

log = logging.getLogger(__name__)

LOC = re.compile(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\s\]]+)\s*(?:\]\]>)?\s*</loc>")
SKIP = re.compile(r"(?i)/(blog|news|magazine|pages?|cms|content|account|cart|checkout|search|brand|marchi|cantine|produttori|regioni|categoria|category|collections)(/|$)|\.(jpg|png|webp|pdf)$")


def _fetch_xml(client: Client, url: str) -> str:
    r = client.get(url)
    if r is None:
        return ""
    body = r.content
    if url.endswith(".gz") or body[:2] == b"\x1f\x8b":
        try:
            body = gzip.decompress(body)
        except OSError:
            pass
    return body.decode("utf-8", "ignore")


def sitemap_roots(client: Client, base: str) -> list[str]:
    r = client.get(f"{base}/robots.txt")
    roots = []
    if r is not None:
        roots = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", r.text)
    return roots or [f"{base}/sitemap.xml"]


def product_urls(client: Client, roots: list[str], must_contain: list[str] | None, limit: int) -> list[str]:
    seen_maps, urls = set(), []
    queue = list(roots)
    while queue and len(urls) < limit * 3:
        sm = queue.pop(0)
        if sm in seen_maps or len(seen_maps) > 300:
            continue
        seen_maps.add(sm)
        xml = _fetch_xml(client, sm)
        locs = LOC.findall(xml)
        if "<sitemapindex" in xml:
            # dai priorità alle sotto-sitemap che sembrano di prodotti
            locs.sort(key=lambda u: 0 if re.search(r"(?i)product|prodott|catalog|wine|vin", u) else 1)
            queue.extend(locs)
            continue
        for u in locs:
            if SKIP.search(u):
                continue
            if must_contain and not any(m in u for m in must_contain):
                continue
            urls.append(u)
    # sitemap multilingua: tieni l'italiano
    urls = [u for u in urls if not re.search(r"\.com/(en|de|fr|es|nl|sv)/", u)]
    return list(dict.fromkeys(urls))[:limit]


def crawl_urls(client: Client, store: str, urls: list[str]) -> list[Product]:
    out = []
    for i, u in enumerate(urls, 1):
        r = client.get(u)
        if r is None:
            continue
        p = extract_product(r.text, u, store)
        if p:
            out.append(p)
        if i % 100 == 0:
            log.info("%s: %d/%d pagine, %d prodotti", store, i, len(urls), len(out))
    return out


def crawl(client: Client, store: str, cfg: dict, limit: int) -> list[Product]:
    roots = cfg.get("sitemaps") or sitemap_roots(client, cfg["base"])
    urls = product_urls(client, roots, cfg.get("url_must_contain"), limit)
    log.info("%s: %d URL prodotto dalla sitemap", store, len(urls))
    return crawl_urls(client, store, urls)
