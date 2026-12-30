# Data sources and licences

## Military orders

- **Source:** USAspending.gov, run by the US Treasury, through its public search service: https://api.usaspending.gov/api/v2/search/spending_by_award/
- **What:** contract orders by the Coast Guard, Navy, Army and Air Force from 2015-10-01 to 2026-09-30 that match the word NSN. 14,965 orders.
- **How:** `scripts/fetch.py`, 100 orders a page, one page at a time, with a generic client name. Fetched 2026-12-31.
- **Terms:** we found no terms on the service that limit reuse of the records. The project behind it says, on https://github.com/fedspendingtransparency/usaspending-website/blob/master/LICENSE.md: "As a work of the United States Government, this project is in the public domain within the United States." That page speaks of the software. The records are made by federal agencies.
- **In the repo:** no downloaded file. `examples/orders.json` has 55 orders for six parts, each as order number, stock number, date, quantity and unit price. The short part names are ours. `study/` holds totals and fitted values.
- **Left out on purpose:** seller names and the free text of orders, which can name people. The fetch script does not ask for seller names.

The MIT licence covers the code only.
