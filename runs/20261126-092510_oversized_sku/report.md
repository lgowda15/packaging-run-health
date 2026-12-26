# Run report: 20261126-092510_oversized_sku

**Scenario:** oversized_sku  
**Outcome:** Stopped before solving. Nothing was published.

**What changed in this run:** Added a 128 cm floor lamp. The data is valid; no candidate box is long enough.

## Summary

| | |
|---|---|
| SKUs / candidate boxes | 601 / 50 |
| Max box sizes (k) | 6 |
| Time limit | 120 s |
| Stopped at | diagnosis |
| Solver status | not run |
| Yearly cost | n/a |
| Cost per order | n/a |
| Gap to LP bound | n/a |
| Solve time | n/a |

## Checks

### ERROR · diagnosis · `sku_fits_no_box`

1 SKU(s) fit none of the 50 candidate boxes.

- SKU-0601 (home_decor) needs 130 x 32 x 30 cm with clearance. Closest box B49 is 87 x 70 x 30 cm: 43 cm short on the longest side

**Next step:** Check the SKU's dimensions with the catalogue team first. If they're right, it needs a box the catalogue doesn't have, or to ship outside this model (oversize courier): that's a scoping question for a scientist.


## Hand-off

Paste this if the runbook says to escalate:

```
Run 20261126-092510_oversized_sku (oversized_sku) was stopped at the diagnosis stage.
- sku_fits_no_box: 1 SKU(s) fit none of the 50 candidate boxes
Inputs and this report are in the run folder.
Stages that passed: input.
Question: <what you need decided>
```
