"""A price range for a part: from earlier orders of the same stock number, or else from similar parts."""

import math
from collections import Counter, defaultdict
from datetime import date

GAPS = (1, 99)  # years since the last order: up to 1, more


def years(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days / 365.25


def quantile(pairs, q):
    """Weighted quantile of (value, weight) pairs."""
    pairs = sorted(pairs)
    goal, seen = q * sum(w for _, w in pairs), 0.0
    for v, w in pairs:
        seen += w
        if seen >= goal - 1e-12:
            return v
    return pairs[-1][0]


def by_part(orders):
    parts = defaultdict(list)
    for o in sorted(orders, key=lambda o: (o["date"], o["id"])):
        parts[o["nsn"], o["unit"]].append(o)
    return parts


def repeats(orders):
    """Each order with the last one before it for the same part. Every part counts once in all."""
    out = []
    for hist in by_part(orders).values():
        pairs = []
        for i, o in enumerate(hist):
            before = [p for p in hist[:i] if p["date"] < o["date"]]
            if before:
                pairs.append((before[-1], o))
        out += [(a, b, 1 / len(pairs)) for a, b in pairs]
    return out


def gap(y):
    return next(i for i, g in enumerate(GAPS) if y <= g)


def fit(orders):
    """How far the next price tends to be from the last one, by the time between them. All from past orders."""
    miss = defaultdict(list)
    for a, b, w in repeats(orders):
        miss[gap(years(a["date"], b["date"]))].append((math.log(b["price"] / a["price"]), w))
    f = {"same": {str(i): [quantile(miss[i], 0.1), quantile(miss[i], 0.9)] for i in range(len(GAPS))}, "pairs": {str(i): len(miss[i]) for i in range(len(GAPS))}}
    f["similar_quantity"], f["similar"] = fit_similar(orders)
    return f


def fit_similar(orders):
    """The same for parts never bought before: compare each part's first order with earlier orders of other parts."""
    index, first, rows = Similar(), set(), []
    for o in sorted(orders, key=lambda o: (o["date"], o["id"])):
        if (o["nsn"], o["unit"]) not in first and len(index.orders) > 100:
            near = index.near(o)
            if near:
                rows.append((o, near))
        first.add((o["nsn"], o["unit"]))
        index.add(o)
    miss = lambda s: [math.log(o["price"]) - centre(near, o["qty"], s) for o, near in rows]
    slope = min((sum(map(abs, miss(s / 20))), s / 20) for s in range(-20, 1, 2))[1]
    m = [(v, 1) for v in miss(slope)]
    return slope, [quantile(m, 0.1), quantile(m, 0.9)]


def centre(near, qty, slope):
    return quantile([(math.log(o["price"]) + slope * math.log(qty / o["qty"]), w) for o, w in near], 0.5)


class Similar:
    """Finds past orders of other parts in the same supply class with words in common."""

    def __init__(self, orders=()):
        self.orders, self.by_class, self.count = [], defaultdict(list), Counter()
        for o in orders:
            self.add(o)

    def add(self, o):
        self.orders.append(o)
        self.by_class[o["nsn"][:4]].append(o)
        self.count.update(o["words"])

    def near(self, x, k=15):
        weight = lambda w: math.log(1 + len(self.orders) / (1 + self.count[w]))
        mine, scored = set(x["words"]), {}
        for o in self.by_class[x["nsn"][:4]]:
            if o["unit"] == x["unit"] and o["nsn"] != x["nsn"]:
                score = sum(map(weight, sorted(mine & set(o["words"])))) / (1 + sum(map(weight, sorted(mine | set(o["words"])))))
                scored[o["nsn"]] = (score, o)  # the latest order of each part
        best = sorted(scored.values(), key=lambda t: (-t[0], t[1]["id"]))[:k]
        return [(o, 0.05 + s) for s, o in best] if len(best) >= 3 else []


def price(x, history, similar, f):
    """`history`: earlier orders of this part, oldest first. Returns the middle, the range and the orders used, or None."""
    if history:
        last = history[-1]
        mid = math.log(last["price"])
        low, high = f["same"][str(gap(years(last["date"], x["date"])))]
        used, how = history, "same part"
    else:
        near = similar.near(x) if similar else []
        if not near:
            return None
        mid = centre(near, x["qty"], f["similar_quantity"])
        (low, high), used, how = f["similar"], [o for o, _ in near], "similar parts"
    return {"how": how, "middle": math.exp(mid), "low": math.exp(mid + low), "high": math.exp(mid + high), "used": used}


def position(quote, orders):
    """Where a quote sits among past prices: how many were below, equal and above."""
    tell = lambda p: 0 if abs(p - quote) < 0.005 else 1 if p > quote else -1
    c = Counter(tell(o["price"]) for o in orders)
    return {"below": c[-1], "same": c[0], "above": c[1]}
