import pytest

from spareodds.orders import read, words


def order(text, amount=100.0, psc="5306", date="2020-01-01"):
    return read({"id": "x", "text": text, "amount": amount, "psc": psc, "date": date})


@pytest.mark.parametrize("text, nsn, qty, unit", [
    ("NSN: 5998 01-678-8256 CIRCUIT CARD PART NUMBER: 60599 QUANTITY: 5", "5998-01-678-8256", 5, "EA"),
    ("NSN: 7HH 5998 013278123 0001AA: 2 EA ITEM NAME: COMPONENT REF NO: 370800-001", "5998-01-327-8123", 2, "EA"),
    ("SPARES BUY FOR THE F-16, 151 EACH, CYLINDER, NSN-1620-01-073-4818, PN-2006913-101", "1620-01-073-4818", 151, "EA"),
    ("1,650 EACH BRACKET ADAPTORS, NSN: 1005-01-531-1666.", "1005-01-531-1666", 1650, "EA"),
    ("NSN:2030-01-485-7215\\T\\NPART # FL-2605-34-2\\T\\NREPAIR KIT 1.875 IN \\NQTY: 50 U/I EA", "2030-01-485-7215", 50, "EA"),
    ("(2 EA) WINDOW WIPER NSN: 2090-01-506-1869", "2090-01-506-1869", 2, "EA"),
    ("STUD LINK CHAIN; NSN: 4010 01-630-5616, QTY.: 25FT", "4010-01-630-5616", 25, "FT"),
    ("SENSOR NSN 7R1680014805040PN 45-0353-3 QTY 4", "1680-01-480-5040", 4, "EA")])
def test_reads_how_orders_are_really_written(text, nsn, qty, unit):
    o, why = order(text)
    assert why is None and (o["nsn"], o["qty"], o["unit"], o["price"]) == (nsn, qty, unit, round(100 / qty, 4))


@pytest.mark.parametrize("text, reason", [
    ("NSN: 6130 01-457-8021 BATTERY CHARGER", "no quantity"),
    ("NSN 6140-01-521-5368, QTY 4 EA; NSN 6140-01-463-1618, QTY 6 EA", "several stock numbers"),
    ("REPAIR OF PUMP NSN 4320-01-102-2037 QTY 2", "repair or service"),
    ("OPEN, INSPECT AND REPORT NSN 2910-12-346-9715 QTY 5 EA", "repair or service"),
    ("NSN: 7HH 6120 014785600 0001AA: 3 EA 0001AB: 2 EA", "several delivery lines"),
    ("NSN: 7HH 6680 015688564 0001AA 1 EA INDICATOR 0001AB 1 EA", "several delivery lines"),
    ("NSN: 4330 01-241-7941 KIT QUANTITY: 10 O-RING, QTY 2", "more than one quantity"),
    ("BATTERIES QTY 5, NSN: 01-658-6209", "no full stock number")])
def test_leaves_out_what_it_cannot_price(text, reason):
    assert order(text) == (None, reason)


def test_a_part_number_or_a_length_is_not_a_quantity():
    assert order("NSN 5330-01-475-8804 GASKET PART NUMBER: 110 EA-259 QTY 60")[0]["qty"] == 60
    assert order('NSN 4720-00-274-9356 HOSE 12" LONG')[1] == "no quantity"
    assert order("NSN 6140-01-521-5368 BATTERY QTY 2 YEARS")[1] == "no quantity"


def test_a_stated_price_beats_the_total():
    o, _ = order("NSN 4010-01-630-5616 CHAIN QTY 14 FT @ $16.68/FT SHIPPING $250.00", 483.52)
    assert order("NSN: 4010-01-630-5616; CHAIN, STUD LINK QTY 1 @ $16.68/FT")[0]["unit"] == "FT"
    assert o["price"] == 16.68 and o["worked_out"] == pytest.approx(34.5371)


def test_no_money_no_price():
    for amount in (0, -5, None):
        assert order("NSN 5306-01-642-8613 BOLT QTY 3", amount)[1] == "no amount, quantity or date"


def test_words_leave_out_part_numbers_and_form_words():
    assert words("NSN: 4820 01-332-6811 VALVE, BUTTERFLY PART NUMBER: AB-12C QTY 3") == {"VALVE", "BUTTERFLY"}
