"""Total cost for k = 1..10 box sizes, and where one more size stops paying.

    python sweep_k.py

The saving from size k (cost at k-1 minus cost at k) is the most it is worth
paying per year to carry that size. So the sweep doesn't need to know the
carrying cost: for any guess, the best k is the last one whose saving still
beats it. Writes runs/k_sweep.csv and runs/cost_vs_k.png (about a minute).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import pandas as pd

from run import load_inputs
from runhealth import model
from runhealth.config import RUNS_DIR, Config
from runhealth.costs import cost_matrix, fit_matrix

BLUE, INK, GREY, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"


def sweep(cfg=Config(), ks=range(1, 11)) -> pd.DataFrame:
    skus, boxes = load_inputs()
    fits, cost = fit_matrix(skus, boxes, cfg), cost_matrix(skus, boxes, cfg)
    demand = skus["annual_demand"].to_numpy(dtype=float)
    rows = []
    for k in ks:
        r = model.solve(demand, cost, fits, k, cfg.time_limit_s)
        rows.append({"k": k, "status": r.status, "total_cost_inr": r.objective,
                     "cost_per_order_inr": r.objective / demand.sum(),
                     "gap_to_lp_bound": r.gap, "runtime_s": round(r.runtime_s, 1),
                     "boxes": " ".join(boxes["box_id"].to_numpy()[r.stocked])})
        print(f"k={k:2d}  {r.status:<10} INR {r.objective:,.0f}  ({r.runtime_s:.1f}s)")
    df = pd.DataFrame(rows)
    # Worth carrying size k only if carrying it costs less than this per year.
    df["break_even_carrying_cost_inr"] = -df["total_cost_inr"].diff()
    return df


def best_k(df: pd.DataFrame, carrying_cost: float) -> int:
    """The last k before the first extra size that saves less than it costs to carry."""
    for _, row in df.iloc[1:].iterrows():
        if row["break_even_carrying_cost_inr"] < carrying_cost:
            return int(row["k"]) - 1
    return int(df["k"].max())


def plot(df: pd.DataFrame, cfg=Config(), path=RUNS_DIR / "cost_vs_k.png"):
    crore = df["total_cost_inr"] / 1e7
    saving_lakh = df["break_even_carrying_cost_inr"] / 1e5

    fig, (top, bottom) = plt.subplots(2, 1, figsize=(8, 7.4), sharex=True,
                                      gridspec_kw={"hspace": 0.38})
    for ax in (top, bottom):
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(GREY)
        ax.tick_params(colors=GREY, labelsize=9)
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)

    top.plot(df["k"], crore, color=BLUE, linewidth=2, marker="o", markersize=6)
    for k in (1, 3, 6, 10):
        top.annotate(f"{crore[k - 1]:.1f}", (k, crore[k - 1]), xytext=(0, 9),
                     textcoords="offset points", ha="center", fontsize=8.5, color=INK)
    top.set_ylim(0, crore.max() * 1.15)
    top.set_title("Yearly courier + box cost (INR crore)", loc="left", fontsize=11, color=INK)

    bottom.bar(df["k"][1:], saving_lakh[1:], width=0.6, color=BLUE)
    bottom.set_yscale("log")
    bottom.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    for guess in cfg.carrying_cost_guesses:
        k = best_k(df, guess)
        k = f"{k}+" if k == df["k"].max() else k      # still paying at the last k tried
        bottom.axhline(guess / 1e5, color=GREY, linewidth=1, linestyle="--")
        bottom.text(10.45, guess / 1e5, f"carrying cost {guess / 1e5:,.0f} L\n-> best k = {k}",
                    fontsize=8, color=GREY, va="center")
    bottom.set_title("Saving from adding size k (INR lakh / year, log scale)",
                     loc="left", fontsize=11, color=INK)
    bottom.set_xticks(list(df["k"]))
    bottom.set_xlabel("Box sizes stocked (k)", color=GREY, fontsize=9)

    fig.text(0.01, 0.0, "Synthetic data. Courier and board rates and the carrying-cost "
             "guesses are assumptions (runhealth/config.py).", fontsize=7.5, color=GREY)
    fig.savefig(path, dpi=160, bbox_inches="tight")
    return path


if __name__ == "__main__":
    RUNS_DIR.mkdir(exist_ok=True)
    df = sweep()
    df.to_csv(RUNS_DIR / "k_sweep.csv", index=False)
    print()
    for guess in Config().carrying_cost_guesses:
        print(f"If a size costs INR {guess:,.0f}/year to carry: best k = {best_k(df, guess)}")
    print(f"Chart: {plot(df)}")
