"""Output checks: the solver finished, but is its answer right and usable?

None of these trust the solver. Fit and cost are recomputed from the inputs
with the same rule the model was built from.
"""
import numpy as np
import pandas as pd

from .config import Config
from .findings import ERROR, WARN, INFO, Finding

ESCALATE = ("Escalate to a scientist with this report: the model or solver "
            "settings may need changing.")


def box_mix(assignment, demand, boxes) -> dict:
    """Share of yearly units shipped in each box, keyed by box id."""
    units = pd.Series(demand, index=boxes["box_id"].to_numpy()[assignment]).groupby(level=0).sum()
    return (units / units.sum()).round(6).to_dict()


def check_solver(result, cfg: Config) -> list:
    if result.status == "optimal":
        return []     # CBC proved it; the LP-bound gap is reported but not judged
    if result.status != "feasible_not_proven_optimal":
        return [Finding("output", "solver_status", ERROR,
                        f"Solver returned '{result.status}' after {result.runtime_s:.1f}s",
                        "If diagnosis passed, this shouldn't happen. " + ESCALATE)]

    # Stopped early (time limit) with an answer: how far from the best possible?
    evidence = [f"objective {result.objective:,.0f}"]
    if result.lp_bound:
        evidence.append(f"LP bound {result.lp_bound:,.0f}")
    if result.gap is None or result.gap > cfg.max_gap:
        gap = "unknown" if result.gap is None else f"{result.gap:.1%}"
        return [Finding("output", "optimality_gap", ERROR,
                        f"Solver stopped early after {result.runtime_s:.1f}s; gap to the LP "
                        f"bound is {gap} (limit {cfg.max_gap:.0%}). Holding the report",
                        "Check the time limit in the run config first and rerun with the "
                        "normal one. If it still won't close the gap, " + ESCALATE.lower(),
                        evidence)]
    return [Finding("output", "optimality_gap", WARN,
                    f"Solver stopped early, but within {result.gap:.2%} of the LP bound",
                    "Fine to publish; note it in the report.", evidence)]


def check_answer(result, skus, boxes, demand, cost, fits, k, cfg: Config) -> list:
    out, a = [], result.assignment
    if (a < 0).any():
        missing = skus["sku_id"].to_numpy()[a < 0].tolist()
        return [Finding("output", "unassigned", ERROR,
                        f"{len(missing)} SKUs have no box in the answer", ESCALATE, missing[:10])]

    if len(result.stocked) > k:
        out.append(Finding("output", "too_many_sizes", ERROR,
                           f"{len(result.stocked)} sizes stocked, k = {k}", ESCALATE))

    not_stocked = [s for s, j in zip(skus["sku_id"], a) if j not in result.stocked]
    if not_stocked:
        out.append(Finding("output", "box_not_stocked", ERROR,
                           f"{len(not_stocked)} SKUs assigned to a box that isn't stocked",
                           ESCALATE, not_stocked[:10]))

    rows = np.arange(len(a))
    bad_fit = skus["sku_id"].to_numpy()[~fits[rows, a]].tolist()
    if bad_fit:
        out.append(Finding("output", "fit", ERROR,
                           f"{len(bad_fit)} SKUs assigned to a box they don't fit",
                           ESCALATE, bad_fit[:10]))

    recomputed = float((demand * cost[rows, a]).sum())
    rel = abs(recomputed - result.objective) / result.objective
    if rel > cfg.cost_tolerance:
        out.append(Finding("output", "cost_recompute", ERROR,
                           f"Recomputed cost {recomputed:,.0f} differs from the solver's "
                           f"{result.objective:,.0f} by {rel:.4%}", ESCALATE))

    # Given the boxes chosen, every SKU should sit in its cheapest stocked box.
    open_cost = np.where(fits[:, result.stocked], cost[:, result.stocked], np.inf)
    cheapest = np.array(result.stocked)[open_cost.argmin(axis=1)]
    worse = cost[rows, a] > cost[rows, cheapest] + 1e-9
    if worse.any():
        out.append(Finding("output", "not_cheapest_box", WARN,
                           f"{int(worse.sum())} SKUs aren't in their cheapest stocked box; "
                           "the solver likely stopped early",
                           "Usually goes away with the normal time limit.",
                           skus["sku_id"].to_numpy()[worse][:10].tolist()))
    return out


def check_drift(mix: dict, cost_per_order: float, reference: dict | None, cfg: Config) -> list:
    """Compare with the last signed-off run. A big shift isn't wrong, but
    someone should know before the answer goes out."""
    if not reference:
        return [Finding("drift", "drift", INFO, "No reference run yet, so drift was not checked")]
    out, ref_mix = [], reference["box_mix"]
    ids = set(mix) | set(ref_mix)
    tvd = 0.5 * sum(abs(mix.get(b, 0) - ref_mix.get(b, 0)) for b in ids)
    if tvd > cfg.max_mix_shift:
        moves = sorted(((mix.get(b, 0) - ref_mix.get(b, 0), b) for b in ids), reverse=True)
        out.append(Finding("drift", "box_mix_shift", WARN,
                           f"Box mix moved {tvd:.0%} from the reference run "
                           f"(limit {cfg.max_mix_shift:.0%})",
                           "Check whether demand really changed (season, promotion). If yes, "
                           "publish with this note and tell procurement which boxes to stock up "
                           "on. If not, look for a demand-feed error before publishing.",
                           [f"{b}: {ref_mix.get(b, 0):.1%} -> {mix.get(b, 0):.1%}"
                            for d, b in moves if abs(d) >= 0.02]))
    shift = cost_per_order / reference["cost_per_order"] - 1
    if abs(shift) > cfg.max_cost_per_order_shift:
        out.append(Finding("drift", "cost_per_order_shift", WARN,
                           f"Cost per order {cost_per_order:.1f} vs {reference['cost_per_order']:.1f} "
                           f"in the reference run ({shift:+.0%})",
                           "Same as box_mix_shift: confirm the demand change is real."))
    return out
