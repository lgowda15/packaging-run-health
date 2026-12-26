# Run report: 20261126-092535_one_second_limit

**Scenario:** one_second_limit  
**Outcome:** Held. The solver returned an answer, but a check says it can't be trusted yet.

**What changed in this run:** Solver time limit cut from 120 s to 1 s.

## Summary

| | |
|---|---|
| SKUs / candidate boxes | 600 / 50 |
| Max box sizes (k) | 6 |
| Time limit | 1 s |
| Stopped at | n/a (ran to the end) |
| Solver status | feasible_not_proven_optimal |
| Yearly cost | INR 316,713,434 |
| Cost per order | INR 379.14 |
| Gap to LP bound | 34.16% |
| Solve time | 1.4 s |

## Boxes to stock

| Box | L x W x H (cm) | Share of orders |
|---|---|---|
| B18 | 29 x 22 x 7 | 40.1% |
| B42 | 53 x 48 x 32 | 37.6% |
| B27 | 40 x 31 x 11 | 20.7% |
| B48 | 78 x 49 x 44 | 1.6% |

## Checks

### ERROR · output · `optimality_gap`

Solver stopped early after 1.4s; gap to the LP bound is 34.2% (limit 1%). Holding the report.

- objective 316,713,434
- LP bound 208,532,366

**Next step:** Check the time limit in the run config first and rerun with the normal one. If it still won't close the gap, escalate to a scientist with this report: the model or solver settings may need changing.

### WARN · drift · `box_mix_shift`

Box mix moved 30% from the reference run (limit 15%).

- B42: 7.2% -> 37.6%
- B38: 13.9% -> 0.0%
- B33: 16.5% -> 0.0%

**Next step:** Check whether demand really changed (season, promotion). If yes, publish with this note and tell procurement which boxes to stock up on. If not, look for a demand-feed error before publishing.

### WARN · drift · `cost_per_order_shift`

Cost per order 379.1 vs 250.4 in the reference run (+51%).

**Next step:** Same as box_mix_shift: confirm the demand change is real.


## Hand-off

Paste this if the runbook says to escalate:

```
Run 20261126-092535_one_second_limit (one_second_limit) was held at the output stage.
- optimality_gap: Solver stopped early after 1.4s; gap to the LP bound is 34.2% (limit 1%). Holding the report
Inputs and this report are in the run folder.
Stages that passed: input, diagnosis, solve.
Question: <what you need decided>
```
