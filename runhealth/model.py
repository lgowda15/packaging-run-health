"""The box-size MILP (a p-median problem) and its LP bound.

    y_j  = 1 if box j is stocked                      (binary)
    x_ij = share of SKU i's units packed in box j     (continuous, 0..1)

    min  sum_i sum_j demand_i * cost_ij * x_ij
    s.t. sum_j x_ij = 1          for every SKU i      (every unit gets a box)
         x_ij <= y_j             for every fitting pair (only stocked boxes)
         sum_j y_j <= k                               (at most k sizes)
         x_ij only exists where SKU i fits box j

Why x can stay continuous: once y is fixed, each SKU's cheapest stocked box
is the best choice for all of its units, so an optimal x is 0/1 anyway.
"""
import time
from dataclasses import dataclass, field

import numpy as np
import pulp

# PuLP's solution codes, spelled out for the run report.
SOL_STATUS = {
    pulp.LpSolutionOptimal: "optimal",
    pulp.LpSolutionIntegerFeasible: "feasible_not_proven_optimal",
    pulp.LpSolutionInfeasible: "infeasible",
    pulp.LpSolutionUnbounded: "unbounded",
    pulp.LpSolutionNoSolutionFound: "no_solution_found",
}


@dataclass
class SolveResult:
    status: str                  # one of SOL_STATUS's values
    objective: float | None      # INR per year, from the solver
    lp_bound: float | None       # INR per year, from the LP relaxation
    gap: float | None            # (objective - lp_bound) / objective
    runtime_s: float
    stocked: list = field(default_factory=list)       # box indices with y = 1
    assignment: np.ndarray | None = None               # box index per SKU, -1 if none


def _build(demand, cost, fits, k, relax=False):
    n_skus, n_boxes = fits.shape
    prob = pulp.LpProblem("box_sizes", pulp.LpMinimize)
    y = [pulp.LpVariable(f"y_{j}", 0, 1, cat="Continuous" if relax else "Binary")
         for j in range(n_boxes)]
    pairs = list(zip(*np.nonzero(fits)))            # only (i, j) where SKU i fits
    x = {(i, j): pulp.LpVariable(f"x_{i}_{j}", 0, 1) for i, j in pairs}

    prob += pulp.lpSum(demand[i] * cost[i, j] * x[i, j] for i, j in pairs)
    for i in range(n_skus):
        prob += pulp.lpSum(x[i, j] for j in np.nonzero(fits[i])[0]) == 1, f"assign_{i}"
    for i, j in pairs:
        prob += x[i, j] <= y[j], f"open_{i}_{j}"
    prob += pulp.lpSum(y) <= k, "max_sizes"
    return prob, x, y


def lp_bound(demand, cost, fits, k) -> float | None:
    """Solve with y relaxed to 0..1. No integer answer can cost less than this."""
    prob, _, _ = _build(demand, cost, fits, k, relax=True)
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if prob.sol_status != pulp.LpSolutionOptimal:
        return None
    return pulp.value(prob.objective)


def solve(demand, cost, fits, k, time_limit_s) -> SolveResult:
    prob, x, y = _build(demand, cost, fits, k)
    start = time.perf_counter()
    prob.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=time_limit_s))
    runtime = time.perf_counter() - start

    status = SOL_STATUS.get(prob.sol_status, f"unknown_{prob.sol_status}")
    if status not in ("optimal", "feasible_not_proven_optimal"):
        return SolveResult(status, None, None, None, runtime)

    objective = pulp.value(prob.objective)
    stocked = [j for j, var in enumerate(y) if (var.value() or 0) > 0.5]

    # Each SKU goes to the box carrying the largest share of its units.
    assignment = np.full(fits.shape[0], -1)
    best_share = np.zeros(fits.shape[0])
    for (i, j), var in x.items():
        share = var.value() or 0
        if share > best_share[i]:
            best_share[i], assignment[i] = share, j

    bound = lp_bound(demand, cost, fits, k)
    gap = None if bound is None else (objective - bound) / objective
    return SolveResult(status, objective, bound, gap, runtime, stocked, assignment)
