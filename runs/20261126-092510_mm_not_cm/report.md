# Run report: 20261126-092510_mm_not_cm

**Scenario:** mm_not_cm  
**Outcome:** Stopped before solving. Nothing was published.

**What changed in this run:** Every SKU dimension sent in mm while the column still says cm.

## Summary

| | |
|---|---|
| SKUs / candidate boxes | 600 / 50 |
| Max box sizes (k) | 6 |
| Time limit | 120 s |
| Stopped at | input |
| Solver status | not run |
| Yearly cost | n/a |
| Cost per order | n/a |
| Gap to LP bound | n/a |
| Solve time | n/a |

## Checks

### ERROR · input · `implausible_dims`

skus: 501 rows have a side over 150 cm.

- SKU-0001: 317.0 x 328.0 x 231.0
- SKU-0002: 328.0 x 287.0 x 36.0
- SKU-0003: 344.0 x 296.0 x 244.0
- SKU-0004: 383.0 x 300.0 x 169.0
- SKU-0005: 173.0 x 99.0 x 49.0
- SKU-0006: 365.0 x 348.0 x 121.0
- SKU-0007: 474.0 x 347.0 x 57.0
- SKU-0008: 188.0 x 303.0 x 193.0
- SKU-0009: 169.0 x 130.0 x 12.0
- SKU-0010: 336.0 x 200.0 x 56.0

**Next step:** Check the unit of the feed first (mm? inches?). Send the listed rows back to whoever owns the feed and rerun once fixed. Data problem, not a model problem: no scientist needed.

### ERROR · input · `unit_jump`

median_longest_cm is 275.5 vs 27.6 in the reference run (10.0x). Looks like mm instead of cm.

- median_longest_cm: now 275.50, reference 27.55 (10.0x)
- median_middle_cm: now 206.00, reference 20.60 (10.0x)
- median_shortest_cm: now 55.00, reference 5.50 (10.0x)

**Next step:** Confirm the unit with the feed owner. Don't convert it yourself unless they confirm. Send the listed rows back to whoever owns the feed and rerun once fixed. Data problem, not a model problem: no scientist needed.


## Hand-off

Paste this if the runbook says to escalate:

```
Run 20261126-092510_mm_not_cm (mm_not_cm) was stopped at the input stage.
- implausible_dims: skus: 501 rows have a side over 150 cm
- unit_jump: median_longest_cm is 275.5 vs 27.6 in the reference run (10.0x). Looks like mm instead of cm
Inputs and this report are in the run folder.
Stages that passed: none.
Question: <what you need decided>
```
