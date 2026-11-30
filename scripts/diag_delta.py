"""Quanti prodotti dell'archivio cambiano classificazione con le regole nuove."""
import collections, copy, sys
sys.path.insert(0, ".")
from bacco.db import DB
from bacco.normalize import reclassify, is_wine
db = DB("data/bacco.db")
ps = [p for p in db.products() if p.price and p.available]
print("prodotti disponibili", len(ps))
nw = [p for p in ps if not is_wine(p)]
print("esclusi come non-vino/confezioni", len(nw), collections.Counter(p.store for p in nw).most_common())
ch = collections.Counter(); ex = collections.defaultdict(list)
for p in ps:
    if not is_wine(p): continue
    q = reclassify(copy.deepcopy(p))
    for f in ("wine_type", "region", "country"):
        if getattr(q, f) != getattr(p, f):
            ch[f] += 1; ex[(f, getattr(p, f), getattr(q, f))].append(p.name)
    if q.grapes != p.grapes: ch["grapes"] += 1
    if any(getattr(q, f) != getattr(p, f) for f in ("wine_type", "region", "country")) or q.grapes != p.grapes: ch["almeno un campo"] += 1
print("cambiati", dict(ch))
for k, v in sorted(ex.items(), key=lambda kv: -len(kv[1]))[:25]:
    print(" ", k, len(v), v[:2])
