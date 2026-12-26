"""Fast tests: each break is caught by the check the brief says, and the
fit and cost rules do what the README claims. Runs in a few seconds:
    python -m pytest -q
"""
from dataclasses import replace

import pandas as pd
import pytest

from runhealth import breaks, model
from runhealth.checks_input import input_profile, run_input_checks
from runhealth.checks_output import box_mix, check_answer, check_drift, check_solver
from runhealth.config import Config
from runhealth.costs import cost_matrix, fit_matrix
from runhealth.diagnose import run_diagnosis

CFG = Config()


@pytest.fixture(scope="module")
def clean():
    from runhealth.generate import make_boxes, make_skus
    skus, boxes = make_skus(CFG), make_boxes(CFG)
    reference = {"input_profile": input_profile(skus)}
    return skus, boxes, reference


def errors(findings):
    return {f.check for f in findings if f.severity == "ERROR"}


# --- fit and cost rules ------------------------------------------------------

def test_fit_allows_rotation_and_needs_clearance():
    box = pd.DataFrame({"box_id": ["B"], "length_cm": [30], "width_cm": [20], "height_cm": [10]})
    sku = pd.DataFrame({"length_cm": [8, 28, 29], "width_cm": [28, 18, 18],
                        "height_cm": [18, 8, 8], "weight_kg": [1, 1, 1]})
    fits = fit_matrix(sku, box, CFG)[:, 0]
    assert fits.tolist() == [True, True, False]   # rotated ok; 29 + 2 > 30 not ok


def test_cost_uses_volumetric_weight_when_heavier():
    box = pd.DataFrame({"box_id": ["B"], "length_cm": [50], "width_cm": [40], "height_cm": [30]})
    light = pd.DataFrame({"length_cm": [10], "width_cm": [10], "height_cm": [10], "weight_kg": [1]})
    heavy = light.assign(weight_kg=20)
    vol_kg = 50 * 40 * 30 / CFG.volumetric_divisor            # 12 kg
    material = 2 * (50 * 40 + 50 * 30 + 40 * 30) / 10_000 * CFG.board_rate_per_m2
    assert cost_matrix(light, box, CFG)[0, 0] == pytest.approx(vol_kg * CFG.courier_rate_per_kg + material)
    assert cost_matrix(heavy, box, CFG)[0, 0] == pytest.approx(20 * CFG.courier_rate_per_kg + material)


# --- each break caught where the brief says -----------------------------------

def test_baseline_passes_input_and_diagnosis(clean):
    skus, boxes, ref = clean
    assert not errors(run_input_checks(skus, boxes, ref, CFG))
    assert not errors(run_diagnosis(skus, boxes, fit_matrix(skus, boxes, CFG), CFG.k, CFG))


def test_missing_values_stop_at_input(clean):
    skus, boxes, cfg, _ = breaks.missing_values(*clean[:2], CFG)
    found = run_input_checks(skus, boxes, clean[2], cfg)
    assert "nulls" in errors(found)
    nulls = next(f for f in found if f.check == "nulls")
    assert len(nulls.evidence) == 5                         # every bad row is named


def test_mm_feed_flags_tenfold_jump(clean):
    skus, boxes, cfg, _ = breaks.mm_not_cm(*clean[:2], CFG)
    found = run_input_checks(skus, boxes, clean[2], cfg)
    jump = next(f for f in found if f.check == "unit_jump")
    assert jump.severity == "ERROR" and "mm instead of cm" in jump.message


def test_oversized_sku_passes_input_but_diagnosis_names_it(clean):
    skus, boxes, cfg, _ = breaks.oversized_sku(*clean[:2], CFG)
    assert not errors(run_input_checks(skus, boxes, clean[2], cfg))   # valid data
    found = run_diagnosis(skus, boxes, fit_matrix(skus, boxes, cfg), cfg.k, cfg)
    f = next(f for f in found if f.check == "sku_fits_no_box")
    assert "SKU-0601" in f.evidence[0] and "longest side" in f.evidence[0]


def test_k_below_cover_is_diagnosed():
    # Two SKUs that no single box can hold both of: a long thin one and a flat wide one.
    skus = pd.DataFrame({"sku_id": ["A", "B"], "category": ["x", "x"],
                         "length_cm": [60, 30], "width_cm": [5, 30], "height_cm": [5, 5],
                         "weight_kg": [1, 1], "annual_demand": [10, 10]})
    boxes = pd.DataFrame({"box_id": ["LONG", "WIDE"], "length_cm": [65, 35],
                          "width_cm": [10, 35], "height_cm": [10, 10]})
    found = run_diagnosis(skus, boxes, fit_matrix(skus, boxes, CFG), 1, CFG)
    assert "k_below_cover" in errors(found)


def test_festive_spike_warns_on_mix_but_does_not_stop():
    ref = {"box_mix": {"B1": 0.6, "B2": 0.4}, "cost_per_order": 100.0}
    found = check_drift({"B1": 0.2, "B3": 0.8}, 140.0, ref, CFG)
    assert {f.check for f in found} == {"box_mix_shift", "cost_per_order_shift"}
    assert all(f.severity == "WARN" for f in found)


def test_time_limit_with_big_gap_is_held():
    stopped = model.SolveResult("feasible_not_proven_optimal", 130.0, 100.0, 0.23, 1.0)
    assert errors(check_solver(stopped, CFG)) == {"optimality_gap"}
    close = replace(stopped, objective=100.5, gap=0.005)
    assert not errors(check_solver(close, CFG))


# --- the solver's answer survives its own re-check -------------------------------

def test_small_solve_passes_output_checks(clean):
    skus, boxes = clean[0].head(60).reset_index(drop=True), clean[1]
    cfg = replace(CFG, k=3)
    fits, cost = fit_matrix(skus, boxes, cfg), cost_matrix(skus, boxes, cfg)
    demand = skus["annual_demand"].to_numpy(dtype=float)
    res = model.solve(demand, cost, fits, cfg.k, 60)
    assert res.status == "optimal" and len(res.stocked) <= 3
    assert not errors(check_answer(res, skus, boxes, demand, cost, fits, cfg.k, cfg))
    assert sum(box_mix(res.assignment, demand, boxes).values()) == pytest.approx(1.0)
    assert res.lp_bound <= res.objective + 1e-6
