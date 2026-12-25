"""K-means clustering written by hand, used for the cadres' priority groups."""

from pathlib import Path

import joblib
import numpy as np


class KMeans:
    def __init__(self, k: int = 3, n_starts: int = 10, max_iter: int = 200, seed: int = 42):
        self.k, self.n_starts, self.max_iter, self.seed = k, n_starts, max_iter, seed

    def fit(self, X: np.ndarray, start_centroids: np.ndarray | None = None) -> "KMeans":
        """Find the centroids. K-means can get stuck in a poor answer, so we try
        several random starts and keep the one with the lowest inertia."""
        X = np.asarray(X, dtype=float)
        self.mean, self.std = X.mean(axis=0), X.std(axis=0)
        Z = self.scale(X)  # same scale, otherwise HAZ would outweigh probability
        rng = np.random.default_rng(self.seed)
        self.inertia = np.inf
        for _ in range(1 if start_centroids is not None else self.n_starts):
            start = (self.scale(start_centroids) if start_centroids is not None
                     else Z[rng.choice(len(Z), self.k, replace=False)])
            centroids, inertia = self._one_run(Z, start)
            if inertia < self.inertia:
                self.centroids, self.inertia = centroids, inertia
        return self

    def scale(self, X: np.ndarray) -> np.ndarray:
        return (np.asarray(X, dtype=float) - self.mean) / self.std

    @staticmethod
    def _distances(Z: np.ndarray, centroids: np.ndarray) -> np.ndarray:
        """Squared distance from every point to every centroid."""
        return ((Z[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)

    def _one_run(self, Z: np.ndarray, centroids: np.ndarray) -> tuple[np.ndarray, float]:
        for _ in range(self.max_iter):
            group = self._distances(Z, centroids).argmin(axis=1)      # 1. assign
            new = np.array([Z[group == c].mean(axis=0) if (group == c).any()
                            else centroids[c] for c in range(len(centroids))])  # 2. move
            if np.allclose(new, centroids):  # 3. stop when nothing moves
                break
            centroids = new
        return centroids, float(self._distances(Z, centroids).min(axis=1).sum())

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self._distances(self.scale(X), self.centroids).argmin(axis=1)

    def centroids_original_units(self) -> np.ndarray:
        return self.centroids * self.std + self.mean


def name_clusters(scaled_centroids: np.ndarray) -> dict[int, str]:
    """Name three clusters from their scaled centres [risk probability, HAZ].

    Need goes up when risk is higher and when HAZ is lower, so need = risk - HAZ.
    Most need = urgent, then watch, then routine.
    """
    need = scaled_centroids[:, 0] - scaled_centroids[:, 1]
    order = np.argsort(-need)
    return {int(c): name for c, name in zip(order, ["urgent", "watch", "routine"])}


def priority_group(model: KMeans, risk_probability: float, haz: float) -> str:
    """Priority of one child. Safety rule: a stunted child is ALWAYS urgent, because
    K-means only looks at distances and doesn't know the medical limit of -2."""
    if haz < -2:
        return "urgent"
    names = name_clusters(model.centroids)
    group = names[int(model.predict([[risk_probability, haz]])[0])]
    # The opposite case: not stunted, but in the "urgent" cluster -> watch closely.
    return "watch" if group == "urgent" else group


def save_model(model: KMeans, path: Path) -> None:
    joblib.dump(vars(model), path)


def load_model(path: Path) -> KMeans:
    model = KMeans()
    vars(model).update(joblib.load(path))
    return model
