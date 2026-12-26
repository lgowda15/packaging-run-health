"""Run the clean baseline (and promote it), then all five breaks.
Prints the table from the project brief with what actually happened."""
from runhealth.breaks import SCENARIOS
from runhealth.config import RUNS_DIR
from run import run_scenario
from runhealth.pipeline import promote

EXPECTED = {   # scenario -> (check that should catch it, outcomes it may end in)
    "baseline":         ("all checks",      {"PUBLISHED"}),
    "missing_values":   ("nulls",           {"STOPPED"}),
    "mm_not_cm":        ("unit_jump",       {"STOPPED"}),
    "oversized_sku":    ("sku_fits_no_box", {"STOPPED"}),
    "festive_spike":    ("box_mix_shift",   {"PUBLISHED_WITH_WARNINGS"}),
    # How good CBC's answer is after 1 s depends on the machine. Usually the gap
    # is large and the report is held; on a fast machine it may already be within
    # 1% of the LP bound, and then publishing with a warning is the right call.
    "one_second_limit": ("optimality_gap",  {"HELD", "PUBLISHED_WITH_WARNINGS"}),
}


def main():
    rows = []
    for name in SCENARIOS:
        rec = run_scenario(name)
        if name == "baseline":
            promote(rec)
        caught = [f["check"] for f in rec["findings"] if f["severity"] in ("ERROR", "WARN")]
        check, want = EXPECTED[name]
        ok = rec["outcome"] in want and (check == "all checks" or check in caught)
        rows.append((name, rec["outcome"], ", ".join(caught) or "-", "yes" if ok else "NO",
                     rec["run_id"]))

    lines = ["| Scenario | Outcome | Flagged by | As expected | Run |", "|---|---|---|---|---|"]
    lines += [f"| {' | '.join(r)} |" for r in rows]
    table = "\n".join(lines)
    (RUNS_DIR / "SUMMARY.md").write_text("# Break-it summary\n\n" + table + "\n")
    print("\n" + table)
    if any(r[3] == "NO" for r in rows):
        raise SystemExit("Some scenarios did not end as expected")


if __name__ == "__main__":
    main()
