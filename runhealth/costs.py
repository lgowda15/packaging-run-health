"""The fit rule and the cost of shipping one unit of a SKU in one box.

Kept separate from the model so the output checks can re-run the same rule
on the solver's answer without trusting the solver.
"""
import numpy as np
import pandas as pd

from .config import Config

DIMS = ["length_cm", "width_cm", "height_cm"]


def sorted_dims(df: pd.DataFrame) -> np.ndarray:
    """Each row's three dimensions, longest first. Shape (rows, 3)."""
    return -np.sort(-df[DIMS].to_numpy(dtype=float), axis=1)


def fit_matrix(skus: pd.DataFrame, boxes: pd.DataFrame, cfg: Config) -> np.ndarray:
    """fits[i, j] is True when SKU i fits box j.

    Sort both sets of dimensions longest to shortest, then the SKU fits if
    each of its sides plus the clearance is no longer than the box's matching
    side. (Rotating the item is allowed; sorting is how that is handled.)
    """
    s = sorted_dims(skus) + cfg.clearance_cm      # (n_skus, 3)
    b = sorted_dims(boxes)                        # (n_boxes, 3)
    return (s[:, None, :] <= b[None, :, :]).all(axis=2)


def box_volume_cm3(boxes: pd.DataFrame) -> np.ndarray:
    return boxes[DIMS].prod(axis=1).to_numpy(dtype=float)


def box_material_cost(boxes: pd.DataFrame, cfg: Config) -> np.ndarray:
    """INR of corrugated board per box: surface area x board rate."""
    l, w, h = (boxes[d].to_numpy(dtype=float) for d in DIMS)
    area_m2 = 2 * (l * w + l * h + w * h) / 10_000
    return area_m2 * cfg.board_rate_per_m2


def cost_matrix(skus: pd.DataFrame, boxes: pd.DataFrame, cfg: Config) -> np.ndarray:
    """cost[i, j]: INR to ship one unit of SKU i in box j (fit or not).

    billable kg = max(actual kg, box volume / divisor)
    cost        = courier rate x billable kg + box material
    """
    actual_kg = skus["weight_kg"].to_numpy(dtype=float)[:, None]
    volumetric_kg = (box_volume_cm3(boxes) / cfg.volumetric_divisor)[None, :]
    billable_kg = np.maximum(actual_kg, volumetric_kg)
    return cfg.courier_rate_per_kg * billable_kg + box_material_cost(boxes, cfg)[None, :]
