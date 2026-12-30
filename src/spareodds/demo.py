"""Offline demo: six parts. The last real order of each is held back, so a visitor can quote first and then look."""

import json
from pathlib import Path

from .price import price

ROOT = Path(__file__).resolve().parents[2]


def parts():
    f = json.loads((ROOT / "study/fit.json").read_text())
    groups = {}
    for o in json.loads((ROOT / "examples/orders.json").read_text()):
        groups.setdefault(o["nsn"], []).append(o | {"unit": "EA"})
    out = []
    for nsn, hist in groups.items():
        last = hist[-1]
        past = [o for o in hist if o["date"] < last["date"]]
        r = price(last, past, None, f)
        keep = lambda o: {k: o[k] for k in ("date", "qty", "price", "id")}
        out.append({"nsn": nsn, "name": last["name"], "past": [keep(o) for o in past], "next": keep(last), "low": round(r["low"], 2), "high": round(r["high"], 2), "last": r["middle"]})
    return out


def write(out: Path) -> None:
    rows, study = parts(), json.loads((ROOT / "study/results.json").read_text())
    page = (Path(__file__).parent / "page.html").read_text()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.replace("/*DATA*/null", json.dumps({"parts": rows, "study": study}).replace("</", "<\\/")))
    print(f"{'part':<36}{'last price':>12}{'range for the next order':>30}{'paid next':>12}")
    for r in rows:
        inside = "" if r["low"] <= r["next"]["price"] <= r["high"] else "  outside"
        print(f"{r['name']:<36}{r['last']:>12,.2f}{r['low']:>16,.2f} to {r['high']:>10,.2f}{r['next']['price']:>12,.2f}{inside}")
    s = study["bought_before"]
    print(f"\nSaved study: {s['spareodds']['orders']} later orders of {s['spareodds']['parts']} parts, guessed from earlier orders only")
    print(f"  our range held the price paid: {s['spareodds']['inside_range_pct']}% (goal 80%)")
    print(f"  last price, 25% either way:    {s['last price, 25% either way']['inside_range_pct']}%")
    print("Losing bids are not public, so this is a price position, not a chance of winning.\nwrote", out)
