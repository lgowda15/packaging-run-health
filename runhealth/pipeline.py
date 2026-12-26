"""One run, start to finish:

    inputs -> input checks -> feasibility diagnosis -> solve -> output checks -> report

Any ERROR before the solve stops the run. Any ERROR after it holds the report.
"""
import json
import logging
from datetime import datetime

import numpy as np

from . import model
from .checks_input import input_profile, run_input_checks
from .checks_output import box_mix, check_answer, check_drift, check_solver
from .config import RUNS_DIR, REFERENCE_FILE, Config
from .costs import cost_matrix, fit_matrix
from .diagnose import run_diagnosis
from .findings import has_error, outcome
from .report import append_run_log, write_report


def load_reference() -> dict | None:
    return json.loads(REFERENCE_FILE.read_text()) if REFERENCE_FILE.exists() else None


def promote(rec: dict) -> None:
    """Make this run the one future runs are compared against. Only a run
    that published cleanly can be promoted: you sign off on a known-good run."""
    if rec["outcome"] != "PUBLISHED":
        raise ValueError(f"Won't promote a run that was {rec['outcome']}")
    REFERENCE_FILE.write_text(json.dumps(
        {k: rec[k] for k in ("run_id", "input_profile", "box_mix", "cost_per_order",
                             "boxes_stocked")}, indent=2))


def _logger(run_dir):
    log = logging.getLogger(f"run.{run_dir.name}")
    log.setLevel(logging.INFO)
    log.handlers.clear()
    fmt = logging.Formatter("%(asctime)s %(levelname)-5s %(message)s", "%H:%M:%S")
    for h in (logging.FileHandler(run_dir / "run.log"), logging.StreamHandler()):
        h.setFormatter(fmt)
        log.addHandler(h)
    return log


def run(skus, boxes, cfg: Config = Config(), scenario="baseline", notes="",
        reference=None) -> dict:
    run_id = f"{datetime.now():%Y%m%d-%H%M%S}_{scenario}"
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    log = _logger(run_dir)
    skus.to_csv(run_dir / "skus.csv", index=False)     # keep the exact inputs with the run
    boxes.to_csv(run_dir / "boxes.csv", index=False)

    rec = {"run_id": run_id, "scenario": scenario, "notes": notes,
           "k": cfg.k, "time_limit_s": cfg.time_limit_s,
           "n_skus": len(skus), "n_boxes": len(boxes), "stopped_at": None,
           "status": None, "objective_inr": None, "lp_bound_inr": None, "gap": None,
           "runtime_s": None, "cost_per_order": None, "boxes_stocked": [], "box_mix": {},
           "input_profile": None, "findings": []}
    findings = []

    def finish(solved):
        rec["findings"] = [f.as_dict() for f in findings]
        rec["outcome"] = outcome(findings, solved)
        write_report(rec, run_dir, boxes)
        append_run_log(rec)
        log.info("Outcome: %s. Report: %s", rec["outcome"], run_dir / "report.md")
        return rec

    log.info("Run %s: %d SKUs, %d candidate boxes, k=%d", run_id, len(skus), len(boxes), cfg.k)

    # 1. Input checks
    findings += run_input_checks(skus, boxes, reference, cfg)
    if has_error(findings):
        rec["stopped_at"] = "input"
        log.error("Input checks failed: %s",
                  ", ".join(f.check for f in findings if f.severity == "ERROR"))
        return finish(solved=False)
    rec["input_profile"] = input_profile(skus)
    log.info("Input checks passed")

    # 2. Feasibility diagnosis
    fits = fit_matrix(skus, boxes, cfg)
    cost = cost_matrix(skus, boxes, cfg)
    demand = skus["annual_demand"].to_numpy(dtype=float)
    findings += run_diagnosis(skus, boxes, fits, cfg.k, cfg)
    if has_error(findings):
        rec["stopped_at"] = "diagnosis"
        log.error("Diagnosis: this run can't solve. %s",
                  " | ".join(f.message for f in findings if f.severity == "ERROR"))
        return finish(solved=False)
    log.info("Diagnosis passed: every SKU fits at least one box")

    # 3. Solve
    log.info("Solving (time limit %ds)", cfg.time_limit_s)
    res = model.solve(demand, cost, fits, cfg.k, cfg.time_limit_s)
    rec.update(status=res.status, objective_inr=res.objective, lp_bound_inr=res.lp_bound,
               gap=res.gap, runtime_s=res.runtime_s)
    log.info("Solver: %s in %.1fs", res.status, res.runtime_s)

    # 4. Output checks
    findings += check_solver(res, cfg)
    if res.assignment is None:
        rec["stopped_at"] = "solve"
        return finish(solved=False)
    findings += check_answer(res, skus, boxes, demand, cost, fits, cfg.k, cfg)

    rec["boxes_stocked"] = boxes["box_id"].to_numpy()[res.stocked].tolist()
    rec["box_mix"] = box_mix(res.assignment, demand, boxes)
    rec["cost_per_order"] = res.objective / demand.sum()
    findings += check_drift(rec["box_mix"], rec["cost_per_order"], reference, cfg)

    assignments = skus[["sku_id", "category", "annual_demand"]].copy()
    assignments["box_id"] = boxes["box_id"].to_numpy()[res.assignment]
    assignments["unit_cost_inr"] = np.round(cost[np.arange(len(skus)), res.assignment], 2)
    assignments.to_csv(run_dir / "assignments.csv", index=False)

    for f in findings:
        if f.severity in ("ERROR", "WARN"):
            log.warning("%s %s: %s", f.severity, f.check, f.message)
    return finish(solved=True)
