# spareodds: spec

**User.** Someone at a small workshop who has to put a unit price on a request for a military spare part.

**Core idea.** Public order records give totals, not unit prices. But many orders name the part and the quantity in their free text. Read those out, and a real price history appears.

## Acceptance criteria

1. Stock number, quantity and unit are read from the free text in the ways orders are really written.
2. Orders that cannot give one clear unit price are left out, with the reason: repairs, several parts, no quantity.
3. For a part bought before, the tool gives the last price and a range. The range comes only from earlier orders.
4. On later orders the range holds close to 8 of 10 prices, and is compared with a simple fixed range.
5. For a part never bought before, it lists similar parts and says it has no range to rely on.
6. A quote is placed among past prices. Nothing is called a chance of winning.
7. Bad input gives a clear error, and the demo runs offline.

## Out of scope

- The chance of winning. Losing bids are not public.
- What the part costs to make, and whether a shop is approved to make it.
- Orders whose text gives no quantity, which is most of them.
