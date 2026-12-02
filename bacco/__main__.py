"""Uso:
  python -m bacco run --mode nightly|weekly [--stores tannico,xtrawine] [--no-email]
  python -m bacco pack | unpack     # cifra/decifra l'archivio per salvarlo nel repository
  python -m bacco demo              # genera il portale con dati di esempio (senza rete)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
import sys
from pathlib import Path

import yaml

from . import mailer, vivino
from .adapters import shopify, sitemap
from .db import DB
from .http import Client
from .models import Product
from .normalize import is_wine, match_key
from .offers import build
from .site import build_site, decrypt_bytes, encrypt_bytes

ROOT = Path(__file__).resolve().parent.parent
log = logging.getLogger("bacco")

SETTINGS = {"min_rating": 4.3, "min_discount": 15, "bottles_per_order": 6, "cap": "20135"}


def load_cfg() -> tuple[dict, dict]:
    cfg = yaml.safe_load((ROOT / "config" / "stores.yaml").read_text(encoding="utf-8"))
    defaults = cfg.get("defaults", {})
    stores = {}
    for k, s in cfg["stores"].items():
        merged = {**defaults, **s}
        merged["shipping"] = {**defaults.get("shipping", {}), **(s.get("shipping") or {})}
        stores[k] = merged
    return stores, defaults


def crawl_store(key: str, cfg: dict, mode: str, db=None) -> tuple[list[Product], str]:
    client = Client(delay=float(cfg.get("delay", 1.5)))
    adapter = cfg.get("adapter")
    if adapter == "vivino":
        items = vivino.explore(client, cfg.get("min_rating", 4.3), cfg.get("max_pages", 40))
        return items, f"{len(items)} vini con punteggio ≥ {cfg.get('min_rating', 4.3)}"
    if adapter == "shopify":
        for base in [cfg["base"], *cfg.get("alt_bases", [])]:
            if shopify.is_shopify(client, base):
                cfg["base"] = base
                items = shopify.crawl(client, key, base)
                return items, f"catalogo completo ({len(items)})"
        if cfg.get("fallback_adapter") != "sitemap":
            return [], "non raggiungibile"
        adapter = "sitemap"
    if adapter == "sitemap":
        if mode == "weekly" or not cfg.get("_known"):  # negozio mai letto: serve il catalogo
            items = sitemap.crawl(client, key, cfg, int(cfg.get("max_products_weekly", 6000)))
            return items, f"catalogo settimanale ({len(items)})"
        urls = cfg.get("_watch") or []
        items = sitemap.crawl_urls(client, key, urls)
        return items, f"ricontrollo notturno dei prezzi ({len(items)} su {len(urls)} letti)"
    return [], "disattivato"


def add_ratings(products: list[Product], db: DB, budget: int) -> int:
    """Ritorna il numero di ricerche Vivino fatte (il budget è condiviso tra i negozi)."""
    client = Client(delay=6.0)
    # prima i prodotti scontati (servono per gli alert), poi gli altri
    products = sorted(products, key=lambda p: -(p.discount_pct or 0))
    products = [p for p in products if is_wine(p)]
    looked = blocked = 0
    for p in products:
        if p.vivino_rating or p.store == "vivino":
            continue
        key = rating_key(p)
        cached = db.vivino_get(key)
        if cached is not None:
            if not cached["miss"]:
                p.vivino_rating, p.vivino_count, p.vivino_url = cached["rating"], cached["count"], cached["url"]
            continue
        if looked >= budget:
            continue
        looked += 1
        res = vivino.search_rating(client, p)
        if res is vivino.BLOCKED:
            blocked += 1
            if blocked >= 5:
                log.warning("vivino: la ricerca è bloccata (5 rifiuti di fila), interrompo")
                break
            continue
        blocked = 0
        db.vivino_put(key, res)
        if res:
            p.vivino_rating, p.vivino_count, p.vivino_url = res["rating"], res.get("count"), res.get("url")
        if looked % 50 == 0:
            db.commit()
            log.info("vivino: %d ricerche", looked)
    log.info("vivino: %d ricerche in questa esecuzione", looked)
    return looked


def rating_key(p: Product) -> str:
    return match_key(p) + f"|{p.vintage or ''}"


def apply_cached_ratings(products: list[Product], db: DB):
    """Usa i punteggi arrivati dopo la lettura del prodotto (es. dalla ricerca fatta sul Mac)."""
    for p in products:
        if not p.vivino_rating and p.store != "vivino":
            c = db.vivino_get(rating_key(p), max_age_days=365)
            if c and not c["miss"]:
                p.vivino_rating, p.vivino_count, p.vivino_url = c["rating"], c["count"], c["url"]


def ratings_local(args):
    """Da lanciare su un computer di casa (Vivino blocca i server di GitHub).

    Legge l'archivio, cerca su Vivino le bottiglie ancora senza punteggio (prima quelle in sconto)
    e salva i risultati cifrati in ratings/vivino.enc, che la scansione su GitHub importa.
    """
    import time
    from . import http as bhttp
    db = DB(args.db)
    path = Path(args.ratings)
    pw = os.environ["BACCO_PASSWORD"]
    store = json.loads(decrypt_bytes(json.loads(path.read_text()), pw)) if path.exists() else {}
    for k, v in store.items():  # porta nel db locale quello che è già stato trovato
        db.vivino_put(k, v.get("res"))
    bhttp.DEADLINE = time.time() + args.rating_minutes * 60
    products = [p for p in db.products() if p.available and not p.vivino_rating]
    client = Client(delay=6.0)
    products.sort(key=lambda p: -(p.discount_pct or 0))
    looked = blocked = found = 0
    for p in products:
        if not is_wine(p) or p.store == "vivino":
            continue
        k = rating_key(p)
        if k in store or db.vivino_get(k) is not None:
            continue
        if looked >= args.vivino_budget:
            break
        looked += 1
        res = vivino.search_rating(client, p)
        if res is vivino.BLOCKED:
            blocked += 1
            if blocked >= 5:
                log.warning("vivino: bloccato anche da qui, interrompo")
                break
            continue
        blocked = 0
        store[k] = {"res": res, "day": dt.date.today().isoformat()}
        found += bool(res)
        if looked % 25 == 0:
            log.info("vivino: %d ricerche, %d punteggi trovati", looked, found)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(encrypt_bytes(json.dumps(store).encode(), pw)))
    log.info("vivino: %d ricerche, %d punteggi trovati, %d in archivio", looked, found, len(store))


def merge_ratings(args):
    """Importa nel db i punteggi cercati dal computer di casa."""
    path = Path(args.ratings)
    if not path.exists():
        log.info("Nessun file di punteggi da importare")
        return
    db = DB(args.db)
    store = json.loads(decrypt_bytes(json.loads(path.read_text()), os.environ["BACCO_PASSWORD"]))
    for k, v in store.items():
        db.vivino_put(k, v.get("res"))
    db.commit()
    log.info("Importati %d punteggi Vivino", len(store))


def run(args):
    import time
    from concurrent.futures import ThreadPoolExecutor

    from . import http as bhttp

    start = time.time()
    bhttp.DEADLINE = start + args.crawl_minutes * 60
    stores, _ = load_cfg()
    db = DB(args.db)
    only = set(args.stores.split(",")) if args.stores else None
    status = {}
    todo = {}
    for key, cfg in stores.items():
        if only and key not in only:
            continue
        if cfg.get("enabled") is False or cfg.get("adapter") in (None, "none"):
            status[key] = "disattivato"
            continue
        # per la modalità notturna servono gli URL da ricontrollare, letti ora dal db (thread principale)
        cfg["_watch"] = db.watch_urls(key, SETTINGS["min_rating"])
        cfg["_known"] = db.c.execute("SELECT COUNT(*) FROM products WHERE store=?", (key,)).fetchone()[0]
        todo[key] = cfg

    def job(key):
        try:
            return crawl_store(key, todo[key], args.mode, None)
        except Exception as e:  # un negozio che fallisce non deve fermare gli altri
            log.exception("%s fallito", key)
            return [], f"errore: {type(e).__name__}"

    # negozi diversi in parallelo (ogni sito ha comunque le sue pause tra le richieste)
    with ThreadPoolExecutor(max_workers=len(todo) or 1) as ex:
        results = dict(zip(todo, ex.map(job, todo)))

    truncated = bhttp.DEADLINE_HIT
    if truncated:
        log.warning("Tempo massimo raggiunto durante la lettura: cataloghi parziali, nessuna pulizia")
    bhttp.DEADLINE = time.time() + args.rating_minutes * 60
    # salva subito i prodotti letti (anche se poi la ricerca dei punteggi si interrompe)
    for key, (items, _st) in results.items():
        for p in items:
            db.upsert(p)
    db.commit()
    # migrazione: togli dalla cache i "non trovato" salvati il 29/11 mentre Vivino bloccava
    db.c.execute("DELETE FROM vivino WHERE rating IS NULL AND checked = '2026-11-29'")
    budget = args.vivino_budget
    # prima i negozi con più prodotti scontati, così gli alert hanno i punteggi
    order = sorted(results, key=lambda k: -sum(1 for p in results[k][0] if (p.discount_pct or 0) >= SETTINGS["min_discount"]))
    for key in order:
        items, st = results[key]
        if not items and not st.startswith("errore"):
            st += " · nessun prodotto letto (sito cambiato o bloccato?)"
        budget -= add_ratings(items, db, budget=max(budget, 0))
        for p in items:
            db.upsert(p)
        if items and not truncated and ("catalogo" in st or key == "vivino"):
            db.prune(key)
        db.commit()
        status[key] = st
        log.info("%s: %s", key, st)

    publish(db, stores, status, args)


def publish(db: DB, stores: dict, status: dict, args):
    n = db.drop_foreign_vivino()
    if n:
        log.info("vivino: tolte %d offerte di negozi esteri", n)
    products = db.products(max_age_days=4)  # prezzi non ricontrollati da 4 giorni: link probabilmente morto
    apply_cached_ratings(products, db)
    payload = build(products, stores, SETTINGS, db)
    counts = {}
    for p in products:
        counts[p.store] = counts.get(p.store, 0) + 1
    payload["generated"] = dt.datetime.now(dt.timezone.utc).isoformat()
    payload["settings"] = SETTINGS
    payload["stores"] = {
        k: {"name": s.get("name", k), "count": counts.get(k, 0), "fee": None if s["shipping"].get("tiers") else s["shipping"].get("fee"),
            "free_from": s["shipping"].get("free_from"), "verified": bool(s["shipping"].get("verified")),
            "note": s["shipping"].get("note"), "status": status.get(k)}
        for k, s in stores.items()
    }
    pw = os.environ.get("BACCO_PASSWORD")
    if not pw:
        sys.exit("Manca BACCO_PASSWORD")
    out = build_site(payload, pw, args.out)
    log.info("Portale scritto in %s (%d vini, %d offerte)", out, len(payload["wines"]), len(payload["offers"]))

    # alert: solo offerte non ancora segnalate allo stesso prezzo o inferiore
    wines = {w["id"]: w for w in payload["wines"]}
    new = []
    for o in payload["offers"]:
        if db.was_alerted(o["store"], o["url"], o["price"]):
            continue
        w = wines[o["wine_id"]]
        s = next(s for s in w["sellers"] if s["url"] == o["url"])
        new.append({"wine": w, "seller": s})
        db.mark_alerted(o["store"], o["url"], o["price"])
    db.commit()
    (Path(args.out) / "status.json").write_text(json.dumps({"new_offers": len(new), "stores": status}))
    if new and not args.no_email:
        new.sort(key=lambda x: -(x["wine"]["rating"] or 0))
        subj, body = mailer.render(new[:60], os.environ.get("SITE_URL"), SETTINGS["bottles_per_order"])
        mailer.send(subj, body)
    log.info("%d nuove offerte", len(new))


def republish(args):
    """Rigenera il portale dall'archivio esistente, senza scansionare (es. dopo un cambio di grafica)."""
    stores, _ = load_cfg()
    db = DB(args.db)
    args.no_email = True
    publish(db, stores, {}, args)


def sample(args):
    """Diagnostica: per ogni negozio mostra alcuni link prodotto e se si aprono."""
    db = DB(args.db)
    client = Client(delay=1.0)
    for (store,) in db.c.execute("SELECT DISTINCT store FROM products").fetchall():
        rows = db.c.execute("SELECT url FROM products WHERE store=? ORDER BY RANDOM() LIMIT 3", (store,)).fetchall()
        for (u,) in rows:
            r = client.s.get(u, timeout=30, allow_redirects=True)
            print(f"{store:12} {r.status_code} {u} -> {r.url}")


def pack(args):
    pw = os.environ["BACCO_PASSWORD"]
    blob = encrypt_bytes(Path(args.db).read_bytes(), pw)
    Path(args.enc).write_text(json.dumps(blob))


def unpack(args):
    if not Path(args.enc).exists():
        log.info("Nessun archivio precedente: si parte da zero")
        return
    pw = os.environ["BACCO_PASSWORD"]
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    Path(args.db).write_bytes(decrypt_bytes(json.loads(Path(args.enc).read_text()), pw))


def demo(args):
    from .demo import demo_products
    stores, _ = load_cfg()
    db = DB(":memory:")
    for p in demo_products():
        db.upsert(p)
    os.environ.setdefault("BACCO_PASSWORD", "demo")
    args.no_email = True
    publish(db, stores, {k: "dati di esempio" for k in stores}, args)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser(prog="bacco")
    ap.add_argument("cmd", choices=["run", "publish", "sample", "ratings", "merge-ratings", "pack", "unpack", "demo"])
    ap.add_argument("--mode", choices=["nightly", "weekly"], default="nightly")
    ap.add_argument("--stores")
    ap.add_argument("--db", default="data/bacco.db")
    ap.add_argument("--enc", default="state/bacco.db.enc")
    ap.add_argument("--out", default="out")
    ap.add_argument("--ratings", default="ratings/vivino.enc")
    ap.add_argument("--vivino-budget", type=int, default=300)
    ap.add_argument("--no-email", action="store_true")
    ap.add_argument("--crawl-minutes", type=int, default=250, help="tempo massimo per leggere i negozi")
    ap.add_argument("--rating-minutes", type=int, default=60, help="tempo massimo per i punteggi Vivino")
    args = ap.parse_args()
    {"run": run, "publish": republish, "sample": sample, "ratings": ratings_local, "merge-ratings": merge_ratings, "pack": pack, "unpack": unpack, "demo": demo}[args.cmd](args)


if __name__ == "__main__":
    main()
