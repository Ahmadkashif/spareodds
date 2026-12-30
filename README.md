# spareodds

A small workshop that quotes on a military spare part rarely knows what was paid for it before, because public records list order totals and not unit prices. spareodds reads the part and the quantity out of each order's free text, works out the unit price, and shows where a quote sits.

![Demo page: six past prices of an F-15 bolt, a quote of $32.20 and the range for the next order](demo/screenshot.png)

**It does not give a chance of winning.** Losing bids are not public, so nobody can work that out from this data.

## Quick start

```sh
uv run spareodds demo                                             # offline, writes demo/index.html
uv run spareodds price 5306-01-642-8613 --qty 500 --quote 40      # six example parts are included
uv run python scripts/fetch.py                                    # all orders; repeat until it says "all fetched"
```

The full download takes about 200 requests and some minutes. It stops after 100 seconds and goes on from there next time.

## How it works

1. **Read the order.** "NSN: 7HH 5998 013278123 0001AA: 2 EA ITEM NAME: ..." becomes stock number 5998-01-327-8123, quantity 2. A unit price written in the text is used as it stands. Otherwise it is the total divided by the quantity.
2. **Leave out what is unclear.** Repairs, orders for several parts, and orders with no quantity give no unit price.
3. **Give a range.** The middle is the last price paid. The width comes from how far prices moved between two orders of the same part. It is wider when the last order is more than a year old.

These are rules and simple statistics. No language model is used.

## Measured results

**Reading orders.** Of 14,965 orders, 1,912 gave a unit price, for 1,182 parts. Only 208 of those parts were bought on more than one day. We read a random 100 results by hand: 98 were right. We then fixed the cause of the other two.

**The range.** It was set on orders before 2022 and tested on 353 later orders of 62 parts. Each was guessed only from earlier orders, and each part counts the same.

| Range | Held the price paid | Top of range over bottom |
|---|---|---|
| **spareodds** | 80.9% (goal 80%) | 2.63 times |
| Last price, 25% either way | 62.0% | 1.67 times |

With only 62 parts, 80.9% could be anything from about 72% to 90%. Our range holds more because it is wider. What the data adds is how wide it has to be.

**What did not work.**

- **A better middle.** The last price was off by 11.4% in the middle case, and the average of past prices by 12.0%. We also tried adjusting for time and quantity. It was no better, so we took it out. During this work we also went from three time groups to two, because one had only 10 pairs of orders.
- **Parts never bought before.** Guessing from similar parts was off by 77.9% in the middle case, against 81.7% for the middle price in the supply class. That is no use for quoting, so the tool lists the similar parts and gives no range.

```sh
uv run spareodds study    # needs the downloaded orders
```

## Limits

- **Most orders tell too little.** The Defense Logistics Agency buys many spare parts, but in the orders we looked at its text gives an item name and no quantity. It is not covered. For those parts, look in the agency's own bid system.
- **Totals can mislead.** An order's total can hold shipping or testing, and changes when the order does. In 57 orders that also state a unit price, the total divided by the quantity was within 1% of it for 33 and within 10% for 36.
- Some Navy orders may be repairs that the text does not mention. That would explain some large price swings.
- Coast Guard batteries and a few Navy parts make up many of the repeat orders.
- It says nothing about whether you may bid, or what the part costs you to make.

## Data

USAspending.gov, fetched 2026-12-31. The downloaded orders are not in this repo. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Licence

MIT, for the code.
