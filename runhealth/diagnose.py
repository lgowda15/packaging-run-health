"""Feasibility diagnosis: will this run be able to solve, and if not, why?

A solver that says "infeasible" tells you nothing about which row to fix.
These checks run before the solver and name the cause.
"""
import numpy as np
import pulp

from .config import Config
from .costs import sorted_dims
from .findings import ERROR, Finding

SIDES = ["longest", "middle", "shortest"]


def explain_no_fit(sku, sku_dims, boxes, box_dims, cfg: Config) -> str:
    """Name the box that comes closest and the side that is too long."""
    need = sku_dims + cfg.clearance_cm
    shortfall = np.maximum(need[None, :] - box_dims, 0)      # cm short, per box and side
    j = int(shortfall.max(axis=1).argmin())                  # box that misses by least
    side = int(shortfall[j].argmax())
    b = boxes.iloc[j]
    return (f"{sku.sku_id} ({sku.category}) needs "
            f"{need[0]:.0f} x {need[1]:.0f} x {need[2]:.0f} cm with clearance. "
            f"Closest box {b.box_id} is {box_dims[j, 0]:.0f} x {box_dims[j, 1]:.0f} x "
            f"{box_dims[j, 2]:.0f} cm: {shortfall[j, side]:.0f} cm short on the "
            f"{SIDES[side]} side")


def min_boxes_needed(fits: np.ndarray) -> int | None:
    """Smallest number of box sizes that gives every SKU somewhere to go.
    A small set-cover ILP; it solves in well under a second at this size."""
    n_skus, n_boxes = fits.shape
    prob = pulp.LpProblem("min_cover", pulp.LpMinimize)
    y = [pulp.LpVariable(f"y_{j}", cat="Binary") for j in range(n_boxes)]
    prob += pulp.lpSum(y)
    for i in range(n_skus):
        prob += pulp.lpSum(y[j] for j in np.nonzero(fits[i])[0]) >= 1
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if prob.sol_status != pulp.LpSolutionOptimal:
        return None
    return int(round(pulp.value(prob.objective)))


def run_diagnosis(skus, boxes, fits: np.ndarray, k: int, cfg: Config) -> list:
    out = []
    if k < 1:
        out.append(Finding("diagnosis", "k_too_small", ERROR,
                           f"k = {k}: at least one box size must be allowed",
                           "Fix the run configuration."))

    no_fit = np.nonzero(~fits.any(axis=1))[0]
    if len(no_fit):
        s_dims, b_dims = sorted_dims(skus), sorted_dims(boxes)
        out.append(Finding(
            "diagnosis", "sku_fits_no_box", ERROR,
            f"{len(no_fit)} SKU(s) fit none of the {len(boxes)} candidate boxes",
            "Check the SKU's dimensions with the catalogue team first. If they're right, "
            "it needs a box the catalogue doesn't have, or to ship outside this model "
            "(oversize courier): that's a scoping question for a scientist.",
            [explain_no_fit(skus.iloc[i], s_dims[i], boxes, b_dims, cfg) for i in no_fit]))
        return out    # the cover check below can't mean anything until every SKU fits something

    if not fits.all(axis=0).any():   # no single box fits everything
        need = min_boxes_needed(fits)
        if need is not None and need > k:
            out.append(Finding("diagnosis", "k_below_cover", ERROR,
                               f"k = {k}, but at least {need} box sizes are needed to fit every SKU",
                               "Raise k to at least the number shown, or ask a scientist "
                               "whether some SKUs should leave the model."))
    return out
