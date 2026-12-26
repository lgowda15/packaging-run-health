# Run report: 20261126-092510_festive_spike

**Scenario:** festive_spike  
**Outcome:** Published with warnings. Read them before anyone acts on it.

**What changed in this run:** Demand for kitchen, electronics and home decor x5 (festive season).

## Summary

| | |
|---|---|
| SKUs / candidate boxes | 600 / 50 |
| Max box sizes (k) | 6 |
| Time limit | 120 s |
| Stopped at | n/a (ran to the end) |
| Solver status | optimal |
| Yearly cost | INR 833,575,361 |
| Cost per order | INR 388.70 |
| Gap to LP bound | 0.96% |
| Solve time | 23.1 s |

## Boxes to stock

| Box | L x W x H (cm) | Share of orders |
|---|---|---|
| B29 | 38 x 27 x 17 | 33.2% |
| B34 | 40 x 31 x 25 | 27.8% |
| B39 | 47 x 41 x 29 | 15.7% |
| B36 | 60 x 34 x 19 | 14.1% |
| B42 | 53 x 48 x 32 | 6.5% |
| B48 | 78 x 49 x 44 | 2.7% |

## Checks

### WARN · drift · `box_mix_shift`

Box mix moved 92% from the reference run (limit 15%).

- B29: 0.0% -> 33.2%
- B34: 0.0% -> 27.8%
- B39: 0.0% -> 15.7%
- B36: 0.0% -> 14.1%
- B38: 13.9% -> 0.0%
- B33: 16.5% -> 0.0%
- B27: 20.7% -> 0.0%
- B18: 40.1% -> 0.0%

**Next step:** Check whether demand really changed (season, promotion). If yes, publish with this note and tell procurement which boxes to stock up on. If not, look for a demand-feed error before publishing.

### WARN · drift · `cost_per_order_shift`

Cost per order 388.7 vs 250.4 in the reference run (+55%).

**Next step:** Same as box_mix_shift: confirm the demand change is real.

