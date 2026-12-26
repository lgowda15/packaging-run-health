"""Five ways to break a run on purpose, plus the clean baseline.

Each function takes clean inputs and returns damaged copies, the config to
run with, and a note saying what was done. The originals are never touched.
"""
from dataclasses import replace

import pandas as pd

from .config import Config


def baseline(skus, boxes, cfg):
    return skus, boxes, cfg, "Nothing. Clean synthetic inputs."


def missing_values(skus, boxes, cfg):
    s = skus.copy()
    s.loc[[11, 87, 302], "weight_kg"] = None
    s.loc[[45, 410], "length_cm"] = None
    return s, boxes, cfg, "Blanked weight on 3 SKUs and length on 2, as a partial feed would."


def mm_not_cm(skus, boxes, cfg):
    s = skus.copy()
    for col in ("length_cm", "width_cm", "height_cm"):
        s[col] = (s[col] * 10).round(0)
    return s, boxes, cfg, "Every SKU dimension sent in mm while the column still says cm."


def oversized_sku(skus, boxes, cfg):
    lamp = {"sku_id": f"SKU-{len(skus) + 1:04d}", "category": "home_decor",
            "length_cm": 128.0, "width_cm": 30.0, "height_cm": 28.0,
            "weight_kg": 6.5, "annual_demand": 900}
    s = pd.concat([skus, pd.DataFrame([lamp])], ignore_index=True)
    return s, boxes, cfg, ("Added a 128 cm floor lamp. The data is valid; "
                           "no candidate box is long enough.")


def festive_spike(skus, boxes, cfg):
    s = skus.copy()
    gifting = s["category"].isin(["kitchen", "electronics", "home_decor"])
    s.loc[gifting, "annual_demand"] = s.loc[gifting, "annual_demand"] * 5
    return s, boxes, cfg, "Demand for kitchen, electronics and home decor x5 (festive season)."


def one_second_limit(skus, boxes, cfg):
    return skus, boxes, replace(cfg, time_limit_s=1), "Solver time limit cut from 120 s to 1 s."


SCENARIOS = {
    "baseline": baseline,
    "missing_values": missing_values,
    "mm_not_cm": mm_not_cm,
    "oversized_sku": oversized_sku,
    "festive_spike": festive_spike,
    "one_second_limit": one_second_limit,
}
