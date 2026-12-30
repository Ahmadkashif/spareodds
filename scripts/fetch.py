"""Downloads military supply orders whose description gives a stock number, one page at a time, into data/."""

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data"
URL = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
AGENCIES = {"uscg": "U.S. Coast Guard", "navy": "Department of the Navy", "army": "Department of the Army", "air": "Department of the Air Force"}
FIELDS = ["Award ID", "Description", "Award Amount", "Base Obligation Date", "PSC", "generated_internal_id"]


def page(agency, year, n):
    body = {"filters": {"award_type_codes": ["A", "B", "C", "D"], "keywords": ["NSN"],
                        "time_period": [{"start_date": f"{year - 1}-10-01", "end_date": f"{year}-09-30", "date_type": "new_awards_only"}],
                        "agencies": [{"type": "awarding", "tier": "subtier", "name": agency}]},
            "fields": FIELDS, "limit": 100, "page": n, "sort": "Award ID", "order": "asc"}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "spareodds-fetch/0.1"})
    for wait in (5, 20, None):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError) as e:
            if wait is None or getattr(e, "code", 500) in (401, 403, 422, 429):
                raise
            time.sleep(wait)


def main(first=2016, last=2026, budget=100):
    OUT.mkdir(exist_ok=True)
    start = time.time()
    for key, agency in AGENCIES.items():
        for year in range(first, last + 1):
            path, rows, n = OUT / f"{key}-{year}.json", [], 1
            if path.exists():
                continue
            while n <= 100:  # the service stops at 10,000 rows
                if time.time() - start > budget:
                    print("time is up, run again to go on from", key, year)
                    return
                d = page(agency, year, n)
                rows += [{"id": r["generated_internal_id"], "award": r["Award ID"], "text": r["Description"] or "", "amount": r["Award Amount"], "date": r["Base Obligation Date"], "psc": (r["PSC"] or {}).get("code")} for r in d["results"]]
                if not d["page_metadata"]["hasNext"]:
                    break
                n += 1
                time.sleep(0.2)
            path.write_text(json.dumps(rows))
            print(key, year, len(rows), flush=True)
    print("all fetched")


if __name__ == "__main__":
    main(budget=int(sys.argv[1]) if len(sys.argv) > 1 else 100)
