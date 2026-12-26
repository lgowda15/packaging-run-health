"""Every number the project depends on, in one place.

All rates and thresholds below are ASSUMPTIONS chosen to be plausible for
Indian e-commerce parcels. None of them come from a real company. Change them
here and every module picks up the change.
"""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RUNS_DIR = ROOT / "runs"
REFERENCE_FILE = DATA_DIR / "reference.json"   # the last run someone signed off


@dataclass(frozen=True)
class Config:
    # --- synthetic data -------------------------------------------------
    seed: int = 42
    n_skus: int = 600
    n_candidate_boxes: int = 50

    # --- fit rule ---------------------------------------------------------
    clearance_cm: float = 2.0          # added to every SKU dimension before comparing

    # --- cost per order (INR) --------------------------------------------
    volumetric_divisor: float = 5000.0  # cm^3 per billable kg (courier convention)
    courier_rate_per_kg: float = 45.0   # INR per billable kg
    board_rate_per_m2: float = 60.0     # INR per m^2 of 3-ply corrugated board

    # --- model ------------------------------------------------------------
    k: int = 6                          # max box sizes to stock
    time_limit_s: int = 120             # normal production time limit

    # --- input checks -----------------------------------------------------
    max_plausible_dim_cm: float = 150.0
    max_plausible_weight_kg: float = 30.0
    unit_jump_ratio: float = 5.0        # median dim vs reference; >=5x smells like mm

    # --- output checks ----------------------------------------------------
    max_gap: float = 0.01               # 1% gap to the LP bound, or the report is held
    cost_tolerance: float = 1e-6        # recomputed cost vs solver objective (relative)
    max_mix_shift: float = 0.15         # total-variation distance in box mix vs reference
    max_cost_per_order_shift: float = 0.10

    # --- k sweep ----------------------------------------------------------
    # Yearly cost of carrying one more box size: storage, minimum order
    # quantities, packing-station slots, picker mistakes. Nobody outside a real
    # operation knows this number, so the sweep reads off the best k for a few
    # guesses (INR per size per year) instead of pretending to know one.
    carrying_cost_guesses: tuple = (1_000_000.0, 10_000_000.0, 25_000_000.0)
