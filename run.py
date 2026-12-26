"""Run one scenario.

    python run.py                          # clean baseline
    python run.py --scenario mm_not_cm     # one of the breaks
    python run.py --promote                # baseline, then make it the reference
    python run.py --k 4 --time-limit 30
"""
import argparse
from dataclasses import replace

import pandas as pd

from runhealth.breaks import SCENARIOS
from runhealth.config import DATA_DIR, Config
from runhealth.generate import write_inputs
from runhealth.pipeline import load_reference, promote, run


def load_inputs():
    if not (DATA_DIR / "skus.csv").exists():
        write_inputs()
    return pd.read_csv(DATA_DIR / "skus.csv"), pd.read_csv(DATA_DIR / "boxes.csv")


def run_scenario(name, cfg=Config()):
    skus, boxes = load_inputs()
    skus, boxes, cfg, notes = SCENARIOS[name](skus, boxes, cfg)
    return run(skus, boxes, cfg, scenario=name, notes=notes, reference=load_reference())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="baseline", choices=SCENARIOS)
    ap.add_argument("--k", type=int, default=Config.k)
    ap.add_argument("--time-limit", type=int, default=Config.time_limit_s)
    ap.add_argument("--promote", action="store_true",
                    help="if the run publishes cleanly, make it the reference run")
    args = ap.parse_args()

    rec = run_scenario(args.scenario, replace(Config(), k=args.k, time_limit_s=args.time_limit))
    if args.promote:
        promote(rec)
        print(f"Promoted {rec['run_id']} to reference")
