"""Input checks: is the data fit to feed the model at all?

Order matters. If the schema is wrong nothing else can be read, so the run
stops there. Otherwise every check runs, so one report lists every problem
at once instead of making someone fix them one rerun at a time.
"""
import numpy as np
import pandas as pd

from .config import Config
from .costs import DIMS, sorted_dims
from .findings import ERROR, INFO, Finding

SKU_COLUMNS = {"sku_id": "text", "category": "text", "length_cm": "number",
               "width_cm": "number", "height_cm": "number", "weight_kg": "number",
               "annual_demand": "number"}
BOX_COLUMNS = {"box_id": "text", "length_cm": "number", "width_cm": "number",
               "height_cm": "number"}

FIX_WITH_OWNER = ("Send the listed rows back to whoever owns the feed and rerun once "
                  "fixed. Data problem, not a model problem: no scientist needed.")


def check_schema(df: pd.DataFrame, columns: dict, table: str) -> list:
    out = []
    missing = [c for c in columns if c not in df.columns]
    if missing:
        out.append(Finding("input", "schema", ERROR,
                           f"{table}: missing columns {missing}", FIX_WITH_OWNER))
    for col, kind in columns.items():
        if col in df.columns and kind == "number" and not pd.api.types.is_numeric_dtype(df[col]):
            # A column that should be numbers but isn't: show the values that broke it.
            bad = df.loc[pd.to_numeric(df[col], errors="coerce").isna() & df[col].notna(), col]
            out.append(Finding("input", "schema", ERROR,
                               f"{table}.{col} should be numeric; {len(bad)} values aren't",
                               FIX_WITH_OWNER, bad.head(10).astype(str).tolist()))
    return out


def check_nulls(df: pd.DataFrame, columns: dict, table: str, id_col: str) -> list:
    cols = [c for c in columns if c in df.columns]
    bad = df[df[cols].isna().any(axis=1)]
    if bad.empty:
        return []
    evidence = [f"{r[id_col]}: missing {', '.join(c for c in cols if pd.isna(r[c]))}"
                for _, r in bad.iterrows()]
    return [Finding("input", "nulls", ERROR,
                    f"{table}: {len(bad)} rows have missing values", FIX_WITH_OWNER, evidence)]


def check_duplicates(df: pd.DataFrame, id_col: str, table: str) -> list:
    dupes = df[df[id_col].duplicated(keep=False)][id_col].unique().tolist()
    if not dupes:
        return []
    return [Finding("input", "duplicate_ids", ERROR,
                    f"{table}: {len(dupes)} ids appear more than once", FIX_WITH_OWNER, dupes[:10])]


def check_ranges(skus: pd.DataFrame, boxes: pd.DataFrame, cfg: Config) -> list:
    out = []
    for table, df, id_col in (("skus", skus, "sku_id"), ("boxes", boxes, "box_id")):
        nonpos = df[(df[DIMS] <= 0).any(axis=1)]
        if not nonpos.empty:
            out.append(Finding("input", "non_positive", ERROR,
                               f"{table}: {len(nonpos)} rows have a dimension <= 0",
                               FIX_WITH_OWNER, nonpos[id_col].head(10).tolist()))

    too_big = skus[(skus[DIMS] > cfg.max_plausible_dim_cm).any(axis=1)]
    if not too_big.empty:
        out.append(Finding("input", "implausible_dims", ERROR,
                           f"skus: {len(too_big)} rows have a side over "
                           f"{cfg.max_plausible_dim_cm:.0f} cm",
                           "Check the unit of the feed first (mm? inches?). " + FIX_WITH_OWNER,
                           [f"{r.sku_id}: {r.length_cm} x {r.width_cm} x {r.height_cm}"
                            for r in too_big.head(10).itertuples()]))

    bad_kg = skus[(skus["weight_kg"] <= 0) | (skus["weight_kg"] > cfg.max_plausible_weight_kg)]
    if not bad_kg.empty:
        out.append(Finding("input", "implausible_weight", ERROR,
                           f"skus: {len(bad_kg)} rows have weight outside "
                           f"(0, {cfg.max_plausible_weight_kg:.0f}] kg",
                           FIX_WITH_OWNER, bad_kg["sku_id"].head(10).tolist()))

    bad_demand = skus[skus["annual_demand"] < 0]
    if not bad_demand.empty:
        out.append(Finding("input", "negative_demand", ERROR,
                           f"skus: {len(bad_demand)} rows have negative demand",
                           FIX_WITH_OWNER, bad_demand["sku_id"].head(10).tolist()))
    return out


def input_profile(skus: pd.DataFrame) -> dict:
    """Medians of each sorted side and of weight. Stored with the reference run."""
    s = sorted_dims(skus.dropna(subset=DIMS))
    return {"median_longest_cm": float(np.median(s[:, 0])),
            "median_middle_cm": float(np.median(s[:, 1])),
            "median_shortest_cm": float(np.median(s[:, 2])),
            "median_weight_kg": float(skus["weight_kg"].median())}


def check_unit_jump(skus: pd.DataFrame, reference: dict | None, cfg: Config) -> list:
    """A whole feed in the wrong unit still passes every row-level check if the
    numbers happen to look sane. Comparing medians with the last good run is
    what catches it: mm instead of cm moves every median by 10x."""
    if not reference:
        return [Finding("input", "unit_jump", INFO,
                        "No reference run yet, so units were not compared")]
    now, ref = input_profile(skus), reference["input_profile"]
    jumps = {key: now[key] / ref[key] for key in now
             if not (1 / cfg.unit_jump_ratio < now[key] / ref[key] < cfg.unit_jump_ratio)}
    if not jumps:
        return []
    worst = max(jumps, key=lambda key: abs(np.log(jumps[key])))
    guess = "mm instead of cm" if worst.endswith("_cm") and jumps[worst] > 1 else "a unit change"
    return [Finding("input", "unit_jump", ERROR,
                    f"{worst} is {now[worst]:.1f} vs {ref[worst]:.1f} in the reference run "
                    f"({jumps[worst]:.1f}x). Looks like {guess}",
                    "Confirm the unit with the feed owner. Don't convert it yourself unless "
                    "they confirm. " + FIX_WITH_OWNER,
                    [f"{key}: now {now[key]:.2f}, reference {ref[key]:.2f} ({r:.1f}x)"
                     for key, r in jumps.items()])]


def run_input_checks(skus, boxes, reference, cfg: Config) -> list:
    schema = (check_schema(skus, SKU_COLUMNS, "skus")
              + check_schema(boxes, BOX_COLUMNS, "boxes"))
    if schema:
        return schema
    return (check_nulls(skus, SKU_COLUMNS, "skus", "sku_id")
            + check_nulls(boxes, BOX_COLUMNS, "boxes", "box_id")
            + check_duplicates(skus, "sku_id", "skus")
            + check_duplicates(boxes, "box_id", "boxes")
            + check_ranges(skus, boxes, cfg)
            + check_unit_jump(skus, reference, cfg))
