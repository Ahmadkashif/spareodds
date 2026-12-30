import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import demo, study
from .orders import NSN, SAME
from .price import Similar, position, price

ROOT = Path(__file__).resolve().parents[2]
NOTE = "Losing bids are not public, so this shows where a price sits, not a chance of winning."


def number(text):
    m = NSN.fullmatch(text.strip().upper())
    if not m:
        raise ValueError(f"{text!r} is not a stock number. Write it like 5998-01-326-8730")
    return "-".join(m.groups())


def orders_from(path):
    if path is None:
        found = study.load(ROOT / "data")[0]
        if found:
            return found, "downloaded orders"
        path = ROOT / "examples/orders.json"
    rows = json.loads(Path(path).read_text())
    for r in rows:
        if not {"id", "nsn", "date", "qty", "price"} <= set(r) or not (r["qty"] > 0 and r["price"] > 0):
            raise ValueError(f"{path}: each order needs id, nsn, date, qty and price, both above zero")
        date.fromisoformat(r["date"])
        r["unit"], r["words"] = r.get("unit", "EA"), r.get("name", "").upper().split()
    return rows, str(Path(path).name)


def tell(a):
    nsn, unit = number(a.nsn), SAME.get(a.unit.upper(), a.unit.upper())
    day = date.fromisoformat(a.date).isoformat()
    if a.qty < 1 or (a.quote is not None and not 0 < a.quote < float("inf")):
        raise ValueError("quantity and quote must be above zero")
    orders, source = orders_from(a.orders)
    known = sorted((o for o in orders if o["date"] < day), key=lambda o: (o["date"], o["id"]))
    history = [o for o in known if (o["nsn"], o["unit"]) == (nsn, unit)]
    x = {"nsn": nsn, "unit": unit, "qty": a.qty, "date": day, "words": a.name.upper().split()}
    r = price(x, history, Similar(known), json.loads((ROOT / "study/fit.json").read_text()))
    print(f"{nsn}, {a.qty} {unit}, from {source} before {day}")
    if not r:
        print("No past order of this part or of anything similar. No range given.")
        return 1
    for o in r["used"][-8:]:
        print(f"  {o['date']}  {o['qty']:>6} {o['unit']}  ${o['price']:>12,.2f}  {o['nsn']}  {o['id'].split('_')[2] if o['id'].count('_') > 2 else o['id']}")
    if r["how"] == "similar parts":
        print("This part has no past order here. The orders above are for other parts in the same supply class.\nIn our test such a guess was usually off by half or more, so there is no range to rely on.")
        return 1
    print(f"Last price ${r['middle']:,.2f}. In past orders, 8 of 10 next prices fell in the range ${r['low']:,.2f} to ${r['high']:,.2f}.")
    if a.quote is not None:
        p, n = position(a.quote, r["used"]), len(r["used"])
        where = "inside" if r["low"] <= a.quote <= r["high"] else "below" if a.quote < r["low"] else "above"
        print(f"Your ${a.quote:,.2f} is {where} that range. Of {n} past price{'s' * (n > 1)}, {p['below']} below yours, {p['same']} the same, {p['above']} above.")
    print(NOTE)
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="spareodds", description="What the military paid before for a spare part, and where a quote sits.")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("price", help="price history and range for one stock number")
    c.add_argument("nsn")
    c.add_argument("--qty", type=int, default=1)
    c.add_argument("--unit", default="EA")
    c.add_argument("--quote", type=float, help="your unit price")
    c.add_argument("--name", default="", help="words that name the part, used to find similar ones")
    c.add_argument("--date", default=date.today().isoformat(), help="use only orders before this day")
    c.add_argument("--orders", type=Path, help="your own list of past orders (JSON)")
    sub.add_parser("study", help="rerun the measurements, needs the downloaded orders")
    d = sub.add_parser("demo", help="offline demo, writes a page")
    d.add_argument("--out", type=Path, default=Path("demo/index.html"))
    a = p.parse_args(argv)
    try:
        if a.command == "price":
            return tell(a)
        if a.command == "study":
            orders, about = study.load(ROOT / "data")
            if not orders:
                raise ValueError("no orders in data/. Run: uv run python scripts/fetch.py")
            f, result = study.run(orders, about)
            (ROOT / "study/fit.json").write_text(json.dumps(f, indent=1) + "\n")
            (ROOT / "study/results.json").write_text(json.dumps(result, indent=1) + "\n")
            print(json.dumps(result, indent=1))
        else:
            demo.write(a.out)
    except (ValueError, TypeError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0
