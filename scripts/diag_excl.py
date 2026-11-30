import collections, random, re, sys
sys.path.insert(0, ".")
from bacco.db import DB
from bacco.normalize import NOT_WINE, _BUNDLE
db = DB("data/bacco.db")
ps = [p for p in db.products() if p.price and p.available]
c = collections.Counter(); ex = collections.defaultdict(list)
for p in ps:
    m = NOT_WINE.search(p.name or "") or _BUNDLE.search(p.name or "")
    if m:
        k = m.group(0).lower().strip(); k = re.sub(r"\d", "N", k); c[k] += 1; ex[k].append(p.name)
for k, n in c.most_common(45):
    random.seed(k); print(n, repr(k), [x[:70] for x in random.sample(ex[k], min(3, len(ex[k])))])
