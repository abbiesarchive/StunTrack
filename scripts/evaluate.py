"""Run all evaluations from the proposal and write docs/evaluation.md

Run by hand:  python scripts/evaluate.py
(run prepare_data.py, train_knn.py and train_kmeans.py first)
"""

import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import silhouette_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import astar, bayes_net, road_graph  # noqa: E402
from core.kmeans import KMeans, load_model, name_clusters  # noqa: E402
from core.rules import classify_status, risk_level  # noqa: E402
from core.zscore import calculate_haz, load_who_table  # noqa: E402
from scripts.prepare_data import clean, load_main_block  # noqa: E402

# 15 example families: only the factors that are present (all others are "no").
LBW, SHORT, NO_BF = "LowBirthWeight", "ShortMother", "NoExclusiveBreastfeeding"
LATRINE, WATER, POOR = "UnimprovedLatrine", "UntreatedWater", "LowIncome"
SCENARIOS = [[], [LBW], [SHORT], [NO_BF], [POOR], [LATRINE], [WATER], [LATRINE, WATER],
             [LBW, SHORT], [SHORT, NO_BF], [LBW, NO_BF], [LBW, LATRINE, WATER],
             [SHORT, LATRINE, WATER], [LBW, SHORT, NO_BF],
             [LBW, SHORT, NO_BF, LATRINE, WATER, POOR]]


def table(frame: pd.DataFrame) -> str:
    """A pandas table as Markdown."""
    lines = ["| " + " | ".join(map(str, frame.columns)) + " |", "|" + "---|" * len(frame.columns)]
    lines += ["| " + " | ".join(map(str, row)) + " |" for row in frame.itertuples(index=False)]
    return "\n".join(lines)


def evaluate_rules() -> str:
    data = clean(load_main_block())
    truth = data["haz"].map(classify_status)
    direct = (data["haz_ours"].map(classify_status) == truth).mean()

    # The file doesn't say if a child was measured lying or standing. Where our HAZ
    # differs, test if WHO's 0.7 cm correction explains the difference.
    tables = {s: load_who_table(s) for s in ("M", "F")}
    corrected = []
    for r in data.itertuples():
        z = r.haz_ours
        if abs(z - r.haz) > 0.011:
            position = "standing" if r.age_days < 731 else "lying"
            other = calculate_haz(r.height_cm, r.sex, min(r.age_days, 1856), position, tables[r.sex])
            z = other if abs(other - r.haz) <= 0.011 else z
        corrected.append(classify_status(z))
    explained = (pd.Series(corrected, index=data.index) == truth).mean()
    return f"""## 1. Logic rules vs the dataset (target 100%)

Tested on {len(data):,} children.

| Comparison | Same status |
|---|---|
| Our HAZ, measuring position unknown | {direct:.2%} |
| After allowing for WHO's 0.7 cm lying/standing correction | {explained:.2%} |

The dataset doesn't record the measuring position. In the second row we inferred it from
the dataset's own z-score, so it explains the differences but isn't an independent test.
In the app we ask for the position.
"""


def evaluate_knn() -> str:
    report = json.loads((ROOT / "models" / "knn_results.json").read_text())
    test = pd.DataFrame(report["test"]).T.reset_index(names="Method")
    for c in ["accuracy", "precision", "recall", "f1", "f2"]:
        test[c] = test[c].map("{:.3f}".format)
    for c in ["tp", "fp", "fn", "tn"]:
        test[c] = test[c].astype(int)
    cv = pd.DataFrame(report["cv"]).drop(columns="majority").round(3)
    majority = cv[pd.DataFrame(report["cv"])["majority"]].drop(columns="min_votes")
    return f"""## 2. KNN without height

Trained on {report['n_train']:,} children, tested once on {report['n_test']:,} others.

{table(test)}

- Majority-vote KNN beats "always not stunted" on recall, but **not** the simple
  weight-for-age rule. We report this as it is.
- Because a missed child is the worst mistake, the app warns with fewer votes. This finds
  more stunted children but gives more false alarms. The setting was chosen by F2 (recall
  counts more) using only the training data.
- KNN with height is much better only because the label is calculated from height (leakage).

**Majority vote, 5-fold cross-validation on the training data**

{table(majority)}

**All vote limits we tried**

{table(cv)}
"""


def evaluate_bayes_net() -> str:
    def network_or(factor: str, fixed: dict[str, bool]) -> float:
        others = {f: False for f in bayes_net.FACTORS} | fixed
        yes = bayes_net.stunting_risk(others | {factor: True})
        no = bayes_net.stunting_risk(others | {factor: False})
        return (yes / (1 - yes)) / (no / (1 - no))

    odds = pd.DataFrame([
        ["Low birth weight", bayes_net.OR_LOW_BIRTH_WEIGHT, network_or(LBW, {})],
        ["Short mother", bayes_net.OR_SHORT_MOTHER, network_or(SHORT, {})],
        ["No exclusive breastfeeding", bayes_net.OR_NO_EXCLUSIVE_BF, network_or(NO_BF, {})],
        ["Bad latrine, when water is untreated", bayes_net.OR_LATRINE_AND_WATER,
         network_or(LATRINE, {WATER: True})],
        ["Low income", bayes_net.OR_LOW_INCOME, network_or(POOR, {})],
    ], columns=["Factor", "Published OR", "Network OR"]).round(2)

    rows = []
    for number, present in enumerate(SCENARIOS, 1):
        risk = bayes_net.stunting_risk({f: f in present for f in bayes_net.FACTORS})
        rows.append([number, ", ".join(present) or "none", f"{risk:.1%}", risk_level(risk), ""])
    scenarios = pd.DataFrame(rows, columns=["#", "Factors present", "Risk", "Level", "Checked by team"])
    return f"""## 3. Bayesian network

Baseline risk p0 = {bayes_net.BASELINE:.4f}, calibrated so the overall
P(Stunting) = {bayes_net.query('Stunting', {}):.1%} (SSGI 2024: 19.8%).

{table(odds)}

These match by construction: it shows we coded the table correctly, not that the network
predicts well.

**15 written scenarios** (the last column is for the team to fill in against the papers)

{table(scenarios)}

**Early warning recall: not measured.** This needs children with known risk factors AND a
later height measurement. The Jeneponto data has neither, so we can't claim a number.
"""


def evaluate_kmeans() -> str:
    data = pd.read_csv(ROOT / "data" / "processed" / "simulated_screenings.csv")
    X = data[["risk", "haz"]].to_numpy()
    rng = np.random.default_rng(42)
    rows = []
    for k in range(2, 9):
        model = KMeans(k).fit(X)
        Z = model.scale(X)
        rows.append([k, round(model.inertia, 1), round(silhouette_score(Z, model.predict(X)), 3),
                     round(silhouette_score(Z, rng.integers(0, k, len(X))), 3)])
    result = pd.DataFrame(rows, columns=["K", "Inertia", "Silhouette", "Silhouette of random groups"])
    # Elbow = the point furthest below the straight line from first to last K.
    x = np.linspace(0, 1, len(result))
    inertia = result["Inertia"].to_numpy()
    y = (inertia - inertia[-1]) / (inertia[0] - inertia[-1])
    elbow = int(result["K"][int(np.argmax(1 - x - y))])
    best = int(result.loc[result["Silhouette"].idxmax(), "K"])
    final = load_model(ROOT / "models" / "kmeans.joblib")
    group, centres = final.predict(X), final.centroids_original_units()
    groups = pd.DataFrame([[name, f"{centres[c, 0]:.2f}", f"{centres[c, 1]:.2f}",
                            int((group == c).sum()), f"{data['stunted'][group == c].mean():.0%}"]
                           for c, name in name_clusters(final.centroids).items()],
                          columns=["Group", "Centre: risk", "Centre: HAZ", "Children", "Stunted"])
    return f"""## 4. K-means priority groups

**The risk answers here are simulated** (HAZ is real), because the dataset has no family
risk factors. See `scripts/train_kmeans.py`.

{table(result)}

Elbow method suggests K = {elbow}; the best silhouette is at K = {best}. The app uses K = 3
because the proposal needs three groups that cadres can act on: urgent, watch, routine.

{table(groups)}

K-means doesn't follow the medical limit of -2 exactly. So the app adds one safety rule: a
stunted child is always urgent, and only stunted children are urgent.
"""


def evaluate_search() -> str:
    graph = road_graph.load_graph()
    roads, coords = road_graph.to_roads(graph)
    places = road_graph.attach_to_roads(graph, road_graph.load_facilities())
    # Puskesmas only: these locations are reliable, and they are far enough apart to
    # give the algorithms a real search problem.
    goals = set(places.loc[places["kind"] == "puskesmas", "node"].astype(int))
    homes = random.Random(42).sample(sorted(set(coords) - goals), 30)
    methods = {"A*": lambda s: astar.astar_route(roads, coords, s, goals),
               "UCS": lambda s: astar.ucs_route(roads, s, goals),
               "Greedy": lambda s: astar.greedy_route(roads, coords, s, goals),
               "BFS": lambda s: astar.bfs_route(roads, s, goals)}
    best = {s: methods["UCS"](s).distance_m for s in homes}
    rows = []
    for name, search in methods.items():
        found, seconds = [], []
        for s in homes:
            times = []
            for _ in range(5):  # repeat, and keep the middle time, to reduce noise
                t = time.perf_counter()
                route = search(s)
                times.append(time.perf_counter() - t)
            found.append(route)
            seconds.append(sorted(times)[2])
        rows.append([name, f"{np.mean([r.distance_m for r in found]):.0f}",
                     f"{sum(abs(r.distance_m - best[s]) < 0.01 for r, s in zip(found, homes))}/30",
                     f"{np.mean([r.nodes_expanded for r in found]):.0f}",
                     f"{np.mean([r.max_frontier for r in found]):.0f}",
                     f"{np.mean(seconds) * 1000:.2f}"])
    result = pd.DataFrame(rows, columns=["Method", "Mean distance (m)", "Shortest route found",
                                         "Mean nodes expanded", "Mean max frontier", "Mean time (ms)"])
    return f"""## 5. Route search

30 random homes to the nearest puskesmas, on {len(coords):,} intersections.

{table(result)}

A* expands fewer nodes than UCS with the same distance, but each step costs more because it
calculates straight-line distances to the puskesmas.
"""


def main() -> None:
    parts = [evaluate_rules(), evaluate_knn(), evaluate_bayes_net(), evaluate_kmeans(),
             evaluate_search(), """## 6. Whole website

TODO (team): usability test with 3-5 people. Note the time per task and the short
questionnaire, compared with looking up the WHO table by hand.
"""]
    text = "# Evaluation\n\nCreated by `python scripts/evaluate.py`. Don't edit the numbers by hand.\n\n"
    (ROOT / "docs" / "evaluation.md").write_text(text + "\n".join(parts), encoding="utf-8")
    print("\n".join(parts))


if __name__ == "__main__":
    main()
