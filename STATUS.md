# Status

**State:** done.

**Tests:** `uv run pytest`: `29 passed`

**Demo:** `uv run spareodds demo` (offline, under a second, writes `demo/index.html`)

| Criterion | Evidence |
|---|---|
| 1. Reads orders | `test_reads_how_orders_are_really_written`, 98 of 100 read by hand |
| 2. Leaves out the unclear | `test_leaves_out_what_it_cannot_price` |
| 3. Range from earlier orders only | `test_the_test_never_looks_ahead` |
| 4. Range holds | `study/results.json`: 80.9% against 62.0% for a fixed range |
| 5. Parts never bought | `test_a_part_never_bought_uses_other_parts_and_says_so` |
| 6. Position, not chance | `test_position_counts`, `test_command_line` |
| 7. Errors and offline demo | `test_command_line`, `test_demo_page_is_self_contained` |

## Known gaps

- Orders of the Defense Logistics Agency that we looked at state no quantity, so that large buyer is not covered.
- Only 62 parts were bought again in the test years, so the range figure is uncertain (about 72% to 90%).
- No useful price for a part that was never bought before.
