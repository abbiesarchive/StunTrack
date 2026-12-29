"""K-Nearest Neighbours written by hand with NumPy.

Question it answers: "Do children with a similar age, sex and weight tend to be
stunted?" Height is NOT used: the label is calculated from height, so using it
would leak the answer (data leakage).
"""

from pathlib import Path

import joblib
import numpy as np

FEATURES = ["age_months", "sex_code", "weight_kg"]
SEX_CODES = {"F": 0, "M": 1}


class KNNClassifier:
    """KNN for two classes: 0 = not stunted, 1 = stunted."""

    def __init__(self, k: int = 5, metric: str = "euclidean", min_votes: int | None = None):
        if metric not in ("euclidean", "manhattan"):
            raise ValueError("metric must be 'euclidean' or 'manhattan'")
        self.k = k
        self.metric = metric
        # Votes needed to say "stunted". The default is a normal majority.
        # A lower number misses fewer stunted children but gives more false alarms.
        self.min_votes = min_votes if min_votes is not None else k // 2 + 1

    def fit(self, X: np.ndarray, y: np.ndarray) -> "KNNClassifier":
        """KNN has no real training: remember the data and the scaling range."""
        X = np.asarray(X, dtype=np.float32)
        self.low = X.min(axis=0)
        span = X.max(axis=0) - self.low
        self.span = np.where(span == 0, 1, span)  # avoid dividing by zero
        self.X = self._scale(X)
        self.y = np.asarray(y, dtype=np.int8)
        return self

    def _scale(self, X: np.ndarray) -> np.ndarray:
        """Min-max scaling, so months and kilograms count equally."""
        return (np.asarray(X, dtype=np.float32) - self.low) / self.span

    def neighbour_labels(self, X: np.ndarray, chunk: int = 500) -> np.ndarray:
        """Labels of the k nearest training children, nearest first."""
        X = self._scale(X)
        result = []
        # Work in small chunks: all distances at once would need too much memory.
        for start in range(0, len(X), chunk):
            part = X[start:start + chunk]
            distance = np.zeros((len(part), len(self.X)), dtype=np.float32)
            for f in range(X.shape[1]):
                gap = part[:, f, None] - self.X[None, :, f]
                # The square root is skipped: it doesn't change who is nearest.
                distance += gap * gap if self.metric == "euclidean" else np.abs(gap)
            nearest = np.argpartition(distance, self.k - 1, axis=1)[:, :self.k]
            order = np.argsort(np.take_along_axis(distance, nearest, 1), axis=1)
            result.append(self.y[np.take_along_axis(nearest, order, 1)])
        return np.vstack(result)

    def votes(self, X: np.ndarray) -> np.ndarray:
        """How many of the k neighbours are stunted."""
        return self.neighbour_labels(X).sum(axis=1)

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.votes(X) >= self.min_votes).astype(int)


def classification_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Confusion matrix and scores for the "stunted" class."""
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0

    def f_score(beta: float) -> float:
        bottom = beta**2 * precision + recall
        return (1 + beta**2) * precision * recall / bottom if bottom else 0.0

    # F2 is like F1 but counts recall as more important than precision.
    return {"accuracy": (tp + tn) / len(y_true), "precision": precision, "recall": recall,
            "f1": f_score(1), "f2": f_score(2), "tp": tp, "fp": fp, "fn": fn, "tn": tn}


def save_model(model: KNNClassifier, path: Path) -> None:
    joblib.dump(vars(model), path, compress=3)


def load_model(path: Path) -> KNNClassifier:
    model = KNNClassifier()
    vars(model).update(joblib.load(path))
    return model
