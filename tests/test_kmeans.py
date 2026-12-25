import numpy as np
import pytest
from sklearn.cluster import KMeans as SklearnKMeans

from core.kmeans import KMeans, load_model, name_clusters, priority_group, save_model


@pytest.fixture
def points():
    rng = np.random.default_rng(1)
    centres = [(0.4, -3), (0.5, -0.5), (0.1, 0)]
    return np.vstack([rng.normal(c, (0.03, 0.2), size=(60, 2)) for c in centres])


def test_same_inertia_as_sklearn(points):
    ours = KMeans(3).fit(points)
    theirs = SklearnKMeans(3, n_init=10, random_state=0).fit(ours.scale(points))
    assert ours.inertia == pytest.approx(theirs.inertia_)


def test_given_start_centroids(points):
    model = KMeans(3).fit(points, start_centroids=points[[0, 60, 120]])
    assert sorted(np.bincount(model.predict(points))) == [60, 60, 60]


def test_names(points):
    model = KMeans(3).fit(points)
    names = name_clusters(model.centroids)
    assert [names[g] for g in model.predict([[0.4, -3], [0.5, -0.5], [0.1, 0]])] == [
        "urgent", "watch", "routine"]


def test_stunted_child_is_always_urgent(points):
    model = KMeans(3).fit(points)
    assert priority_group(model, 0.01, -2.01) == "urgent"
    assert priority_group(model, 0.4, -1.99) != "urgent"


def test_save_and_load(points, tmp_path):
    model = KMeans(3).fit(points)
    save_model(model, tmp_path / "k.joblib")
    assert (load_model(tmp_path / "k.joblib").predict(points) == model.predict(points)).all()
