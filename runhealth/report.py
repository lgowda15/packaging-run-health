"""Write what a run did: a report for people, a JSON record for tools,
and one line in the shared run log."""
import csv
import json

from .config import RUNS_DIR

OUTCOME_LINE = {
    "PUBLISHED": "Published. All checks passed.",
    "PUBLISHED_WITH_WARNINGS": "Published with warnings. Read them before anyone acts on it.",
    "HELD": "Held. The solver returned an answer, but a check says it can't be trusted yet.",
    "STOPPED": "Stopped before solving. Nothing was published.",
}
LOG_FIELDS = ["run_id", "scenario", "outcome", "stopped_at", "k", "time_limit_s", "status",
              "objective_inr", "gap", "runtime_s", "boxes_stocked", "errors", "warnings"]


def _fmt(x, pattern):
    """Format a number, or 'n/a' if the run never produced it."""
    return "n/a" if x is None else pattern.format(x)


def write_report(rec: dict, run_dir, boxes) -> None:
    (run_dir / "run.json").write_text(json.dumps(rec, indent=2, default=str))

    L = [f"# Run report: {rec['run_id']}", "",
         f"**Scenario:** {rec['scenario']}  ",
         f"**Outcome:** {OUTCOME_LINE[rec['outcome']]}", ""]
    if rec.get("notes"):
        L += [f"**What changed in this run:** {rec['notes']}", ""]

    L += ["## Summary", "", "| | |", "|---|---|",
          f"| SKUs / candidate boxes | {rec['n_skus']} / {rec['n_boxes']} |",
          f"| Max box sizes (k) | {rec['k']} |",
          f"| Time limit | {rec['time_limit_s']} s |",
          f"| Stopped at | {rec['stopped_at'] or 'n/a (ran to the end)'} |",
          f"| Solver status | {rec['status'] or 'not run'} |",
          f"| Yearly cost | {_fmt(rec['objective_inr'], 'INR {:,.0f}')} |",
          f"| Cost per order | {_fmt(rec['cost_per_order'], 'INR {:.2f}')} |",
          f"| Gap to LP bound | {_fmt(rec['gap'], '{:.2%}')} |",
          f"| Solve time | {_fmt(rec['runtime_s'], '{:.1f} s')} |",
          ""]

    if rec["box_mix"]:
        dims = boxes.set_index("box_id")
        L += ["## Boxes to stock", "", "| Box | L x W x H (cm) | Share of orders |",
              "|---|---|---|"]
        for b, share in sorted(rec["box_mix"].items(), key=lambda kv: -kv[1]):
            d = dims.loc[b]
            L.append(f"| {b} | {d.length_cm} x {d.width_cm} x {d.height_cm} | {share:.1%} |")
        L.append("")

    L += ["## Checks", ""]
    shown = [f for f in rec["findings"] if f["severity"] != "INFO"]
    if not shown:
        L += ["All input, diagnosis, output and drift checks passed.", ""]
    for f in shown:
        L += [f"### {f['severity']} · {f['stage']} · `{f['check']}`", "", f["message"] + ".", ""]
        if f["evidence"]:
            L += [f"- {e}" for e in f["evidence"][:10]]
            if len(f["evidence"]) > 10:
                L.append(f"- ... and {len(f['evidence']) - 10} more")
            L.append("")
        if f["action"]:
            L += [f"**Next step:** {f['action']}", ""]
    for f in rec["findings"]:
        if f["severity"] == "INFO":
            L.append(f"_Note: {f['message']}._")

    if rec["outcome"] in ("HELD", "STOPPED"):
        errors = [f for f in rec["findings"] if f["severity"] == "ERROR"]
        stages = ["input", "diagnosis", "solve", "output"]
        reached = stages[:stages.index(rec["stopped_at"]) + 1] if rec["stopped_at"] else stages
        failed = {f["stage"] for f in errors} | {rec["stopped_at"]}
        passed = [s for s in reached if s not in failed]
        L += ["", "## Hand-off", "",
              "Paste this if the runbook says to escalate:", "", "```",
              f"Run {rec['run_id']} ({rec['scenario']}) was {rec['outcome'].lower()} "
              f"at the {rec['stopped_at'] or 'output'} stage.",
              *[f"- {f['check']}: {f['message']}" for f in errors],
              "Inputs and this report are in the run folder.",
              f"Stages that passed: {', '.join(passed) or 'none'}.",
              "Question: <what you need decided>", "```"]

    (run_dir / "report.md").write_text("\n".join(L) + "\n")


def append_run_log(rec: dict) -> None:
    log = RUNS_DIR / "run_log.csv"
    new = not log.exists()
    with log.open("a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=LOG_FIELDS)
        if new:
            w.writeheader()
        w.writerow({
            **{k: rec[k] for k in LOG_FIELDS if k in rec},
            "objective_inr": "" if rec["objective_inr"] is None else round(rec["objective_inr"]),
            "gap": "" if rec["gap"] is None else round(rec["gap"], 5),
            "runtime_s": "" if rec["runtime_s"] is None else round(rec["runtime_s"], 2),
            "boxes_stocked": " ".join(rec["boxes_stocked"]),
            "errors": "; ".join(f["check"] for f in rec["findings"] if f["severity"] == "ERROR"),
            "warnings": "; ".join(f["check"] for f in rec["findings"] if f["severity"] == "WARN"),
        })
