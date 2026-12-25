"""Compare KNN settings, pick one, test it -> models/knn.joblib

Run by hand:  python scripts/train_knn.py   (about one minute)
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, train_test_split

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.knn_model import (FEATURES, SEX_CODES, KNNClassifier,  # noqa: E402
                            classification_metrics, save_model)

K_VALUES = [3, 5, 7]
METRICS = ["euclidean", "manhattan"]


def cross_validate(X: np.ndarray, y: np.ndarray) -> pd.DataFrame:
    """Average scores over 5 folds, for every K, distance and number of votes."""
    folds = list(StratifiedKFold(5, shuffle=True, random_state=42).split(X, y))
    rows = []
    for metric in METRICS:
        # Find the 7 nearest once per fold. The nearest 3 and 5 are simply the
        # first ones in that list, so there's no need to search again.
        found = [(KNNClassifier(max(K_VALUES), metric).fit(X[a], y[a]).neighbour_labels(X[b]), y[b])
                 for a, b in folds]
        for k in K_VALUES:
            for min_votes in range(1, k // 2 + 2):
                scores = pd.DataFrame([
                    classification_metrics(truth, labels[:, :k].sum(axis=1) >= min_votes)
                    for labels, truth in found]).mean()
                rows.append({"k": k, "metric": metric, "min_votes": min_votes,
                             "majority": min_votes == k // 2 + 1,
                             **scores[["accuracy", "precision", "recall", "f1", "f2"]]})
    return pd.DataFrame(rows)


def main() -> None:
    data = pd.read_csv(ROOT / "data" / "processed" / "children.csv")
    data["sex_code"] = data["sex"].map(SEX_CODES)
    y = data["stunted"].to_numpy()
    train, test = train_test_split(np.arange(len(data)), test_size=0.2, stratify=y, random_state=42)
    X = data[FEATURES].to_numpy()

    # Settings are chosen with the training data only. The test data is used once.
    cv = cross_validate(X[train], y[train])
    best_majority = cv[cv["majority"]].sort_values("f1").iloc[-1]
    # F2 counts recall more than precision: missing a child is the worst mistake.
    best = cv.sort_values("f2").iloc[-1]

    def test_scores(k: int, metric: str, votes: int, features: list[str]) -> dict:
        values = data[features].to_numpy()
        model = KNNClassifier(int(k), metric, int(votes)).fit(values[train], y[train])
        return classification_metrics(y[test], model.predict(values[test]))

    m, b = best_majority, best
    results = {
        "Always 'not stunted' (baseline)": classification_metrics(y[test], np.zeros(len(test))),
        "Weight-for-age z < -2 (baseline)":
            classification_metrics(y[test], (data["waz"].to_numpy()[test] < -2).astype(int)),
        f"KNN majority vote (K={m.k}, {m.metric})":
            test_scores(m.k, m.metric, m.min_votes, FEATURES),
        f"KNN used in the app (K={b.k}, {b.metric}, at least {b.min_votes} votes)":
            test_scores(b.k, b.metric, b.min_votes, FEATURES),
        "KNN WITH height (leakage check only)":
            test_scores(m.k, m.metric, m.min_votes, [*FEATURES, "height_cm"]),
    }
    print(cv.round(3).to_string(index=False))
    print(pd.DataFrame(results).T.round(3).to_string())

    model = KNNClassifier(int(b.k), b.metric, int(b.min_votes)).fit(X[train], y[train])
    save_model(model, ROOT / "models" / "knn.joblib")
    report = {"n_train": len(train), "n_test": len(test),
              "cv": cv.to_dict("records"), "test": results}
    (ROOT / "models" / "knn_results.json").write_text(json.dumps(report, indent=1, default=float))


if __name__ == "__main__":
    main()
