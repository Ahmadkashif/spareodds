"""Turns the free text of a military order into a stock number, a quantity and a unit price, or says why it can't."""

import re

NSN = re.compile(r"(?:(?<![0-9A-Z])|(?<=NSN)|(?<=7R)|(?<=7RH))(?<!\d-)(\d{4})[ -]*(\d{2})[ -]*([0-9A-Z]{3})[ -]*(\d{4})(?![\d-]*\d)")
WORDS = {w: i for i, w in enumerate("ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE".split(), 1)}
NUM = r"(\d{1,3}(?:,\d{3})+|\d{1,6})(?![\d.,]*\d|\s*(?:YEAR|MONTH|DAY|HOUR|WEEK)|[/\"'])"
UNIT = r"(?:EACH|EA|SETS?|SE|KITS?|KT|BOX|BX|PACKAGES?|PACK|PKG?|PG|PR|PAIRS?|HD|HUNDRED|ROLLS?|RO|FT|FEET|LOTS?|ASSEMBL(?:Y|IES)|UNITS?|CN|DR|GL|BT)"
QTY = [re.compile(p) for p in (
    rf"\b(?:QTY|QUANTITY|QUANTITIES|QNTY|QTY'S)\b[\s.:;=()-]*(?:OF|IS|REQUIRED|ORDERED|TO BUY)?[\s:.()-]*{NUM}(?:\s*({UNIT})\b)?",
    rf"(?<![\d./#-]){NUM}\s*\(?(EACH|EA)(?![\w-])",
    rf"\(\s*{NUM}\s*\)\s*({UNIT})\b")]
ISSUE = re.compile(rf"\bU/?I\s*[:=-]?\s*({UNIT})\b")
PER = re.compile(rf"\$\s*[\d,.]+\s*/\s*({UNIT})\b")
SAME = {"EACH": "EA", "UNIT": "EA", "UNITS": "EA", "ASSEMBLY": "EA", "ASSEMBLIES": "EA", "SET": "SE", "SETS": "SE", "KIT": "KT", "KITS": "KT", "BOX": "BX", "PAIR": "PR", "PAIRS": "PR", "HUNDRED": "HD", "ROLL": "RO", "ROLLS": "RO", "FEET": "FT", "PACKAGE": "PG", "PACKAGES": "PG", "PACK": "PG", "PK": "PG", "PKG": "PG", "LOTS": "LOT"}
WORK = re.compile(r"\b(REPAIRS?|REPAIRED|OVERHAUL\w*|INSPECT\w*|REFURBISH\w*|OIR|SERVIC\w*|LEASE|RENTAL|CALIBRAT\w*|TEARDOWN|TEST AND EVAL\w*|REMOVAL|INSTALL\w*|RECERTIF\w*|REMANUFACTUR\w*|MAINTENANCE|REWORK|LABOR|DISPOSAL|TRAINING|OPTIONS?)\b")
LINES = re.compile(r"\b(?:\d{4})?A[A-Z]\s*[:=-]?\s*\d+\s*(?:EA|EACH)\b")
MANY = re.compile(r"\b(VARIOUS|MULTIPLE|AND OTHER|ETC|LINE ITEMS|ITEMS)\b")


def clean(text):
    return re.sub(r"\s+", " ", re.sub(r"\\[NTR](?=[^A-Z]|[A-Z])", " ", text.upper())).strip()


def read(order):
    """Returns (record, None) or (None, reason)."""
    text = clean(order["text"])
    nsns = {f"{a}-{b}-{c}-{d}" for a, b, c, d in NSN.findall(text)}
    if not nsns:
        return None, "no full stock number"
    if len(nsns) > 1:
        return None, "several stock numbers"
    if WORK.search(text.replace("REPAIR KIT", "KIT").replace("REPAIR PARTS KIT", "KIT")) or (order["psc"] or "Z")[0].isalpha():
        return None, "repair or service"
    if MANY.search(text):
        return None, "several items"
    rest = NSN.sub(" # ", text)
    if len(LINES.findall(rest)) > 1:
        return None, "several delivery lines"
    hits = [(int(m.group(1).replace(",", "")), m.group(2)) for p in QTY for m in p.finditer(rest)]
    if not hits:
        return None, "no quantity"
    if len({q for q, _ in hits}) > 1:
        return None, "more than one quantity"
    qty = hits[0][0]
    if qty == 0 or not order["amount"] or order["amount"] <= 0 or not order["date"]:
        return None, "no amount, quantity or date"
    issue = ISSUE.search(rest) or PER.search(rest)
    unit = issue.group(1) if issue else next((u for _, u in hits if u), "EA")
    nsn, total = nsns.pop(), order["amount"] / qty
    stated = quoted_price(text)  # better than the total, which can hold shipping or later changes
    return {"id": order["id"], "nsn": nsn, "date": order["date"], "qty": qty, "unit": SAME.get(unit, unit), "amount": order["amount"], "price": stated or round(total, 4), "worked_out": round(total, 4), "stated": stated, "text": text}, None


QUOTED = re.compile(r"(?:@|\bU/P|\bUNIT PRICE(?: OF)?)\s*[:=]?\s*\$?\s*(\d[\d,]*(?:\.\d\d)?)(?![\d.,-]*\d)")
FILLER = set("""NSN PN P/N PART NUMBER NUM NO REF MFG MFR MANUFACTURER QTY QUANTITY OF EA EACH THE FOR AND PURCHASE ITEM NAME NOMENCLATURE NOM NOUN DESC DESCRIPTION NEW SPARE SPARES BUY
IGF OT CL CT CASE FMS CAGE OEM INC LLC CORP CO COMPANY IN TO A AN IS IAW WITH UI UNIT ISSUE PRICE TOTAL DUE ORDER DELIVERY CONTRACT CONTRACTOR SHALL PROVIDE VN PROCUREMENT PROCURE AWARD ON OR AS BY PER""".split())


def quoted_price(text):
    """The unit price, when the order writes it out."""
    found = {m.replace(",", "") for m in QUOTED.findall(text)}
    return float(found.pop()) if len(found) == 1 else None


def words(text):
    """Plain words that may name the part. Part numbers and form words are left out."""
    return {w for w in re.findall(r"(?<![\w/-])[A-Z]{3,}(?![\w/-])", NSN.sub(" ", text)) if w not in FILLER}
