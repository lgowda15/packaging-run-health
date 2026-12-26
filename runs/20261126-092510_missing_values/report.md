# Run report: 20261126-092510_missing_values

**Scenario:** missing_values  
**Outcome:** Stopped before solving. Nothing was published.

**What changed in this run:** Blanked weight on 3 SKUs and length on 2, as a partial feed would.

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

### ERROR · input · `nulls`

skus: 5 rows have missing values.

- SKU-0012: missing weight_kg
- SKU-0046: missing length_cm
- SKU-0088: missing weight_kg
- SKU-0303: missing weight_kg
- SKU-0411: missing length_cm

**Next step:** Send the listed rows back to whoever owns the feed and rerun once fixed. Data problem, not a model problem: no scientist needed.


## Hand-off

Paste this if the runbook says to escalate:

```
Run 20261126-092510_missing_values (missing_values) was stopped at the input stage.
- nulls: skus: 5 rows have missing values
Inputs and this report are in the run folder.
Stages that passed: none.
Question: <what you need decided>
```
