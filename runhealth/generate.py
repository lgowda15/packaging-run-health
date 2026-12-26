"""Synthetic inputs: SKUs, yearly demand, and a catalogue of candidate boxes.

Everything here is made up with a fixed seed, so every run of the project
sees the same "clean" world. The breaks in breaks.py then damage copies of it.
"""
import numpy as np
import pandas as pd

from .config import Config, DATA_DIR

# Category -> (length range, width range, height range in cm, weight range in kg,
#              share of SKUs). Ranges are loose guesses, not measurements.
CATEGORIES = {
    "accessories": ((8, 20), (5, 15), (1, 5), (0.05, 0.4), 0.25),
    "books":       ((20, 28), (13, 20), (2, 5), (0.2, 0.9), 0.15),
    "apparel":     ((25, 35), (20, 30), (3, 8), (0.2, 0.8), 0.20),
    "kitchen":     ((20, 45), (15, 35), (10, 30), (0.5, 4.0), 0.15),
    "electronics": ((15, 50), (10, 40), (5, 25), (0.3, 5.0), 0.15),
    "home_decor":  ((20, 60), (15, 40), (10, 35), (0.5, 6.0), 0.10),
}


def make_skus(cfg: Config) -> pd.DataFrame:
    rng = np.random.default_rng(cfg.seed)
    names = list(CATEGORIES)
    shares = np.array([CATEGORIES[c][4] for c in names])
    cats = rng.choice(names, size=cfg.n_skus, p=shares / shares.sum())

    rows = []
    for i, cat in enumerate(cats):
        (l0, l1), (w0, w1), (h0, h1), (kg0, kg1), _ = CATEGORIES[cat]
        rows.append({
            "sku_id": f"SKU-{i + 1:04d}",
            "category": cat,
            "length_cm": round(rng.uniform(l0, l1), 1),
            "width_cm": round(rng.uniform(w0, w1), 1),
            "height_cm": round(rng.uniform(h0, h1), 1),
            "weight_kg": round(rng.uniform(kg0, kg1), 2),
            # Yearly units: most SKUs sell a little, a few sell a lot.
            "annual_demand": int(rng.lognormal(mean=6.5, sigma=1.2)) + 1,
        })
    return pd.DataFrame(rows)


def make_boxes(cfg: Config) -> pd.DataFrame:
    """Candidate box sizes, small to large, with varied shapes.

    Volumes are spread evenly on a log scale so there are as many small
    candidates as big ones. The last box is large enough for every clean SKU,
    so the clean problem is always feasible for k >= 1.
    """
    rng = np.random.default_rng(cfg.seed + 1)
    n = cfg.n_candidate_boxes - 1
    volumes = np.geomspace(15 * 10 * 4, 75 * 55 * 45, n)

    rows = []
    for j, vol in enumerate(volumes):
        # Pick a shape: width as a share of length, height as a share of width.
        w_ratio = rng.uniform(0.5, 0.95)
        h_ratio = rng.uniform(0.25, 0.9)
        length = (vol / (w_ratio * w_ratio * h_ratio)) ** (1 / 3)
        dims = sorted([round(length), round(length * w_ratio),
                       max(2, round(length * w_ratio * h_ratio))], reverse=True)
        rows.append(dims)
    rows.append([85, 65, 50])  # the catch-all box

    boxes = pd.DataFrame(rows, columns=["length_cm", "width_cm", "height_cm"])
    boxes = boxes.drop_duplicates().reset_index(drop=True)
    boxes.insert(0, "box_id", [f"B{j + 1:02d}" for j in range(len(boxes))])
    return boxes


def write_inputs(cfg: Config = Config()) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    make_skus(cfg).to_csv(DATA_DIR / "skus.csv", index=False)
    make_boxes(cfg).to_csv(DATA_DIR / "boxes.csv", index=False)


if __name__ == "__main__":
    write_inputs()
    print(f"Wrote {DATA_DIR / 'skus.csv'} and {DATA_DIR / 'boxes.csv'}")
