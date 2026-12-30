"""Writes examples/orders.json: a few facts about orders for six parts, for the offline demo. Names are ours."""

import json
from pathlib import Path

from spareodds.study import DEMO_PARTS, load

ROOT = Path(__file__).resolve().parents[1]
orders, _ = load(ROOT / "data")
rows = []
for nsn, name in DEMO_PARTS.items():
    mine = sorted((o for o in orders if o["nsn"] == nsn and o["unit"] == "EA"), key=lambda o: (o["date"], o["id"]))[-15:]
    rows += [{"id": o["id"].split("_")[2], "nsn": nsn, "name": name, "date": o["date"], "qty": o["qty"], "price": round(o["price"], 2)} for o in mine]
(ROOT / "examples/orders.json").write_text("[\n" + ",\n".join(json.dumps(r) for r in rows) + "\n]\n")
print(len(rows), "orders written")
