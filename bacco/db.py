"""Archivio SQLite: prodotti, storico prezzi, cache dei punteggi Vivino, offerte già segnalate."""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path

from .models import Product

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
  store TEXT, url TEXT, data TEXT, first_seen TEXT, last_seen TEXT,
  PRIMARY KEY (store, url));
CREATE TABLE IF NOT EXISTS prices (
  store TEXT, url TEXT, day TEXT, price REAL, list_price REAL,
  PRIMARY KEY (store, url, day));
CREATE TABLE IF NOT EXISTS vivino (
  key TEXT PRIMARY KEY, rating REAL, count INTEGER, url TEXT, name TEXT, checked TEXT);
CREATE TABLE IF NOT EXISTS alerted (
  store TEXT, url TEXT, price REAL, day TEXT, PRIMARY KEY (store, url, price));
"""


def today() -> str:
    return dt.date.today().isoformat()


class DB:
    def __init__(self, path: str | Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.c = sqlite3.connect(str(path))
        self.c.executescript(SCHEMA)

    def upsert(self, p: Product):
        d = today()
        self.c.execute(
            "INSERT INTO products VALUES (?,?,?,?,?) ON CONFLICT(store,url) DO UPDATE SET data=excluded.data, last_seen=excluded.last_seen",
            (p.store, p.url, json.dumps(p.to_dict(), ensure_ascii=False), d, d),
        )
        if p.price is not None:
            self.c.execute("INSERT OR REPLACE INTO prices VALUES (?,?,?,?,?)", (p.store, p.url, d, p.price, p.list_price))

    def products(self, max_age_days: int = 21) -> list[Product]:
        since = (dt.date.today() - dt.timedelta(days=max_age_days)).isoformat()
        rows = self.c.execute("SELECT data, last_seen FROM products WHERE last_seen >= ?", (since,)).fetchall()
        out = []
        for raw, seen in rows:
            d = json.loads(raw)
            d.pop("discount_pct", None)
            p = Product(**d)
            p.checked = seen  # giorno dell'ultimo controllo del prezzo sul sito
            out.append(p)
        return out

    def watch_urls(self, store: str, min_rating: float) -> list[str]:
        """URL da ricontrollare ogni notte: tutto il catalogo noto, in ordine di importanza
        (punteggio alto, poi offerte, poi i prezzi controllati da più tempo). Ci si ferma
        quando finisce il tempo, quindi i più importanti sono sempre aggiornati."""
        rows = self.c.execute("SELECT url, data, last_seen FROM products WHERE store=?", (store,)).fetchall()

        def prio(r):
            d = json.loads(r[1])
            rated = (d.get("vivino_rating") or 0) >= min_rating or bool(d.get("critics"))
            offer = bool(d.get("list_price") and d.get("price") and d["list_price"] > d["price"])
            return (not rated, not offer, r[2])
        return [r[0] for r in sorted(rows, key=prio)]

    def price_history(self, store: str, url: str, days: int = 60) -> list[tuple[str, float]]:
        since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
        return self.c.execute(
            "SELECT day, price FROM prices WHERE store=? AND url=? AND day>=? ORDER BY day", (store, url, since)
        ).fetchall()

    # cache Vivino
    def vivino_get(self, key: str, max_age_days: int = 60):
        row = self.c.execute("SELECT rating, count, url, name, checked FROM vivino WHERE key=?", (key,)).fetchone()
        if not row:
            return None
        if row[4] < (dt.date.today() - dt.timedelta(days=max_age_days)).isoformat():
            return None
        return {"rating": row[0], "count": row[1], "url": row[2], "name": row[3], "miss": row[0] is None}

    def vivino_put(self, key: str, res: dict | None):
        res = res or {}
        self.c.execute("INSERT OR REPLACE INTO vivino VALUES (?,?,?,?,?,?)",
                       (key, res.get("rating"), res.get("count"), res.get("url"), res.get("name"), today()))

    def was_alerted(self, store: str, url: str, price: float) -> bool:
        return self.c.execute("SELECT 1 FROM alerted WHERE store=? AND url=? AND price<=?", (store, url, price)).fetchone() is not None

    def mark_alerted(self, store: str, url: str, price: float):
        self.c.execute("INSERT OR IGNORE INTO alerted VALUES (?,?,?,?)", (store, url, price, today()))

    def prune(self, store: str):
        """Dopo una lettura completa del catalogo, toglie i prodotti del negozio non più trovati."""
        self.c.execute("DELETE FROM products WHERE store=? AND last_seen < ?", (store, today()))

    def drop_foreign_vivino(self):
        from .vivino import is_italian_offer
        rows = self.c.execute("SELECT url FROM products WHERE store='vivino'").fetchall()
        bad = [(u,) for (u,) in rows if not is_italian_offer(u)]
        self.c.executemany("DELETE FROM products WHERE store='vivino' AND url=?", bad)
        return len(bad)

    def commit(self):
        self.c.commit()
