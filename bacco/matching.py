"""Raggruppa la stessa bottiglia venduta su negozi diversi."""
from __future__ import annotations

from collections import defaultdict

from rapidfuzz import fuzz

from .models import Product
from .normalize import match_key


def group_products(products: list[Product], threshold: int = 90) -> list[list[Product]]:
    # blocco per formato + annata + prima parola significativa, poi similarità testuale
    blocks: dict[tuple, list[tuple[str, Product]]] = defaultdict(list)
    for p in products:
        k = match_key(p)
        if not k:
            continue
        toks = k.split()
        for t in set(toks[:3]):  # ogni prodotto in più blocchi, per tollerare ordini diversi
            blocks[(p.format_ml or 750, p.vintage, t)].append((k, p))

    parent: dict[int, int] = {}
    stores: dict[int, set] = {}

    def find(i):
        while parent.setdefault(i, i) != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    idx = {id(p): i for i, p in enumerate(products)}
    pairs = []
    for items in blocks.values():
        if len(items) > 400:  # blocco troppo generico, salta
            continue
        for a in range(len(items)):
            ka, pa = items[a]
            for b in range(a + 1, len(items)):
                kb, pb = items[b]
                if pa.store == pb.store:
                    continue
                if pa.wine_type and pb.wine_type and pa.wine_type != pb.wine_type:
                    continue  # "Centine Rosso" e "Centine Rosé" non sono la stessa bottiglia
                sc = fuzz.token_sort_ratio(ka, kb)
                if sc >= threshold or (fuzz.token_set_ratio(ka, kb) >= 97 and min(len(ka), len(kb)) > 12):
                    pairs.append((sc, idx[id(pa)], idx[id(pb)]))
    # prima le coppie più simili; due gruppi si uniscono solo se non hanno negozi in comune,
    # altrimenti la catena A~B~C finirebbe per mettere insieme bottiglie diverse
    for _, i, j in sorted(set(pairs), reverse=True):
        ri, rj = find(i), find(j)
        if ri == rj:
            continue
        si = stores.get(ri) or {products[i].store}
        sj = stores.get(rj) or {products[j].store}
        if si & sj:
            continue
        parent[ri] = rj
        stores[rj] = si | sj

    groups: dict[int, list[Product]] = defaultdict(list)
    for p in products:
        groups[find(idx[id(p)])].append(p)
    return list(groups.values())
