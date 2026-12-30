"""Guess the unit price of later orders from earlier ones only, next to simple baselines."""

import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

from .orders import read, words
from .price import Similar, by_part, fit, price, quantile

SPLIT = "2022-01-01"
DEMO_PARTS = {"5306-01-642-8613": "Bolt for the F-15", "1620-01-073-6820": "Landing gear toggle for the F-16", "2010-01-445-7940": "Propeller shaft for a patrol boat",
              "5895-01-599-0874": "Ship display unit", "1630-14-560-3697": "Aircraft brake disk", "6140-01-521-5368": "Boat battery"}


def load(folder: Path):
    seen, orders, why, total = set(), [], Counter(), 0
    for path in sorted(folder.glob("*-20??.json")):
        for raw in json.loads(path.read_text()):
            if raw["id"] in seen:
                continue
            seen.add(raw["id"])
            total += 1
            o, reason = read(raw)
            if o:
                orders.append(o | {"words": sorted(words(o["text"])), "from": path.name.split("-")[0]})
            else:
                why[reason] += 1
    return orders, {"orders": total, "with a unit price": len(orders), "left out": dict(why.most_common())}


def score(rows):
    """Every part counts the same, however often it was bought."""
    n = Counter(r["part"] for r in rows)
    w = [(abs(r["guess"] / r["price"] - 1), 1 / n[r["part"]]) for r in rows]
    share = lambda test: round(100 * sum(1 / n[r["part"]] for r in rows if test(r)) / len(n), 1)
    out = {"orders": len(rows), "parts": len(n), "median_error_pct": round(100 * quantile(w, 0.5), 1), "within_10_pct": share(lambda r: abs(r["guess"] / r["price"] - 1) <= 0.1),
           "within_25_pct": share(lambda r: abs(r["guess"] / r["price"] - 1) <= 0.25), "within_factor_2": share(lambda r: abs(math.log(r["guess"] / r["price"])) <= math.log(2))}
    if "low" in rows[0]:
        out |= {"inside_range_pct": share(lambda r: r["low"] <= r["price"] <= r["high"]), "median_high_over_low": round(quantile([(r["high"] / r["low"], 1 / n[r["part"]]) for r in rows], 0.5), 2)}
        out["inside_range_95_pct"] = spread(rows)
    return out


def spread(rows, draws=2000):
    """How much the share inside the range could move if other parts had been drawn (bootstrap over parts)."""
    held = defaultdict(list)
    for r in rows:
        held[r["part"]].append(r["low"] <= r["price"] <= r["high"])
    shares, rng = [sum(v) / len(v) for _, v in sorted(held.items())], random.Random(0)
    means = sorted(sum(rng.choices(shares, k=len(shares))) / len(shares) for _ in range(draws))
    return [round(100 * means[int(draws * q)], 1) for q in (0.025, 0.975)]


def run(orders, about):
    early = [o for o in orders if o["date"] < SPLIT]
    f = fit(early)
    same, new = defaultdict(list), defaultdict(list)
    index = Similar()
    parts, line = by_part(orders), sorted(orders, key=lambda o: (o["date"], o["id"]))
    waiting = 0
    class_prices = defaultdict(list)
    for o in line:
        while line[waiting]["date"] < o["date"]:  # only orders from earlier days are known
            index.add(line[waiting])
            class_prices[line[waiting]["nsn"][:4]].append(line[waiting]["price"])
            waiting += 1
        if o["date"] < SPLIT:
            continue
        part = o["nsn"], o["unit"]
        before = [p for p in parts[part] if p["date"] < o["date"]]
        r = price(o, before, index, f)
        if not r:
            continue
        put = lambda table, name, guess, **k: table[name].append({"part": part, "price": o["price"], "guess": guess} | k)
        if before:
            put(same, "spareodds", r["middle"], low=r["low"], high=r["high"])
            put(same, "last price paid", before[-1]["price"])
            put(same, "last price, 25% either way", before[-1]["price"], low=before[-1]["price"] * 0.75, high=before[-1]["price"] * 1.25)
            put(same, "average of past prices", sum(p["price"] for p in before) / len(before))
        elif not any(p["date"] == o["date"] and p["id"] < o["id"] for p in parts[part]):
            put(new, "spareodds", r["middle"], low=r["low"], high=r["high"])
            put(new, "middle price in the supply class", quantile([(p, 1) for p in class_prices[o["nsn"][:4]]], 0.5))
    stated = [(o["worked_out"], o["stated"]) for o in orders if o["stated"]]
    counts = Counter(o["from"] for o in orders)
    return f, {"split": SPLIT, "first": line[0]["date"], "last": line[-1]["date"], "reading": about, "by_source": dict(counts), "parts": len(parts), "parts_bought_again": sum(len({o["date"] for o in v}) > 1 for v in parts.values()),
               "stated_price_check": {"orders": len(stated), "within_1_pct": sum(abs(a / b - 1) <= 0.01 for a, b in stated), "within_10_pct": sum(abs(a / b - 1) <= 0.1 for a, b in stated)},
               "bought_before": {k: score(v) for k, v in same.items()}, "never_bought_before": {k: score(v) for k, v in new.items()}}
