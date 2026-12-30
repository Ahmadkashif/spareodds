import json
import random
from pathlib import Path

import pytest

from spareodds.cli import main
from spareodds.price import Similar, fit, position, price
from spareodds.study import run

ROOT = Path(__file__).resolve().parents[1]
FIT = json.loads((ROOT / "study/fit.json").read_text())


def o(nsn, day, p, qty=1, unit="EA", words=("VALVE",)):
    return {"id": f"{nsn}{day}{p}{qty}", "nsn": nsn, "date": day, "price": p, "qty": qty, "unit": unit, "words": list(words)}


def test_range_sits_around_the_last_price():
    r = price(o("a", "2024-06-01", 0), [o("a", "2020-01-01", 50.0), o("a", "2024-01-01", 80.0)], None, FIT)
    assert r["how"] == "same part" and r["middle"] == pytest.approx(80) and r["low"] < 80 < r["high"]


def test_an_old_price_gives_a_wider_range():
    width = lambda day: (lambda r: r["high"] / r["low"])(price(o("a", "2024-06-01", 0), [o("a", day, 80.0)], None, FIT))
    assert width("2019-01-01") > width("2024-01-01")


def market(seed=1, parts=150):
    """Synthetic data: each part has its own price level and moves a little between orders."""
    rng, out = random.Random(seed), []
    for i in range(parts):
        level = rng.uniform(1, 9)
        for year in rng.sample(range(2016, 2026), 5):
            out.append(o(f"53{i % 7:02}-01-{i:03}-0000", f"{year}-{rng.randint(1, 12):02}-15", round(2.718 ** (level + rng.gauss(0, 0.2)), 2)))
    return out


def test_range_holds_about_eight_in_ten_on_later_orders():
    _, r = run([x | {"from": "x", "stated": None, "worked_out": x["price"]} for x in market()], {})
    assert 72 <= r["bought_before"]["spareodds"]["inside_range_pct"] <= 88


def test_the_test_never_looks_ahead():
    """Changing a later price must not change the fit or any guess made before it."""
    orders = [x | {"from": "x", "stated": None, "worked_out": x["price"]} for x in market()]
    changed = [x | ({"price": x["price"] * 1000} if x["date"] >= "2025-01-01" else {}) for x in orders]
    assert run(orders, {})[0] == run(changed, {})[0]
    before = [x for x in orders if x["date"] < "2025-01-01"]
    assert fit([x for x in before if x["date"] < "2022-01-01"]) == run(changed, {})[0]


def test_a_part_never_bought_uses_other_parts_and_says_so():
    others = [o(f"4820-01-{i:03}-0000", "2020-01-01", 100.0 + i) for i in range(5)]
    r = price(o("4820-01-999-0000", "2024-01-01", 0), [], Similar(others), FIT)
    assert r["how"] == "similar parts" and len(r["used"]) == 5
    assert price(o("9999-01-999-0000", "2024-01-01", 0), [], Similar(others), FIT) is None


def test_position_counts():
    assert position(10, [o("a", "2020-01-01", p) for p in (5, 10, 10, 12)]) == {"below": 1, "same": 2, "above": 1}


def test_command_line(capsys):
    a = ["--orders", str(ROOT / "examples/orders.json")]
    assert main(["price", "5306-01-642-8613", "--qty", "500", "--quote", "20", "--date", "2021-09-01", *a]) == 0
    out = capsys.readouterr().out
    assert "2021-09" not in out.split("before")[1][12:] and "Losing bids are not public" in out and "Your $20.00 is" in out
    assert main(["price", "5306016428613", "--date", "2010-01-01", *a]) == 1
    for bad in (["price", "bolt"], ["price", "5306-01-642-8613", "--quote", "-1"], ["price", "5306-01-642-8613", "--date", "soon"], ["price", "5306-01-642-8613", "--qty", "0"], ["price", "5306-01-642-8613", "--orders", "none.json"]):
        assert main(bad) == 2
        assert "error:" in capsys.readouterr().err


def test_demo_page_is_self_contained(tmp_path):
    assert main(["demo", "--out", str(tmp_path / "i.html")]) == 0
    text = (tmp_path / "i.html").read_text()
    assert "/*DATA*/null" not in text and "http" not in text and "not public" in text


def test_shipped_examples_hold_facts_only():
    for r in json.loads((ROOT / "examples/orders.json").read_text()):
        assert set(r) == {"id", "nsn", "name", "date", "qty", "price"}
