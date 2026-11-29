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

    def find(i):
        while parent.setdefault(i, i) != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    idx = {id(p): i for i, p in enumerate(products)}
    for items in blocks.values():
        if len(items) > 400:  # blocco troppo generico, salta
            continue
        for a in range(len(items)):
            ka, pa = items[a]
            for b in range(a + 1, len(items)):
                kb, pb = items[b]
                if pa.store == pb.store:
                    continue
                if fuzz.token_sort_ratio(ka, kb) >= threshold or (
                    fuzz.token_set_ratio(ka, kb) >= 97 and min(len(ka), len(kb)) > 12
                ):
                    parent[find(idx[id(pa)])] = find(idx[id(pb)])

    groups: dict[int, list[Product]] = defaultdict(list)
    for p in products:
        groups[find(idx[id(p)])].append(p)
    return list(groups.values())
