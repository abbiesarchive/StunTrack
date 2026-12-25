"""Build the priority groups -> models/kmeans.joblib

Run by hand:  python scripts/train_kmeans.py

IMPORTANT: the Jeneponto data has no family risk factors. Here HAZ is REAL, but the
risk answers are SIMULATED by drawing them from our Bayesian network. This lets us
build the groups, but the result says nothing about real families in Jeneponto.
"""

import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import bayes_net  # noqa: E402
from core.kmeans import KMeans, name_clusters, save_model  # noqa: E402

SIMULATED_PATH = ROOT / "data" / "processed" / "simulated_screenings.csv"


def simulate_screenings(n: int = 1500, seed: int = 42) -> pd.DataFrame:
    """Real HAZ from the dataset + risk answers drawn at random from the network."""
    children = pd.read_csv(ROOT / "data" / "processed" / "children.csv").sample(n, random_state=seed)
    rng = np.random.default_rng(seed)
    combos = [dict(zip(bayes_net.FACTORS, v))
              for v in product([True, False], repeat=len(bayes_net.FACTORS))]
    risks = np.array([bayes_net.stunting_risk(c) for c in combos])
    # How likely each combination is for a stunted / not stunted child.
    chance = {s: np.array([bayes_net.joint_probability({**c, "Stunting": bool(s)},
                                                       bayes_net.BASELINE) for c in combos])
              for s in (0, 1)}
    picks = [rng.choice(len(combos), p=chance[s] / chance[s].sum()) for s in children["stunted"]]
    return pd.DataFrame({"haz": children["haz"].to_numpy(), "risk": risks[picks].round(4),
                         "stunted": children["stunted"].to_numpy(), "risk_is_simulated": True})


def main() -> None:
    data = simulate_screenings()
    data.to_csv(SIMULATED_PATH, index=False)
    model = KMeans(k=3).fit(data[["risk", "haz"]].to_numpy())
    save_model(model, ROOT / "models" / "kmeans.joblib")
    centres = model.centroids_original_units()
    sizes = np.bincount(model.predict(data[["risk", "haz"]].to_numpy()))
    for c, name in name_clusters(model.centroids).items():
        print(f"{name:8} risk={centres[c, 0]:.2f} HAZ={centres[c, 1]:.2f} children={sizes[c]}")


if __name__ == "__main__":
    main()
