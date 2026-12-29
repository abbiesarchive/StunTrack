import numpy as np
import pytest
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import MinMaxScaler

from core.knn_model import KNNClassifier, classification_metrics, load_model, save_model


@pytest.fixture
def data():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(400, 3))
    return X[:300], (X[:300, 0] + X[:300, 1] > 0).astype(int), X[300:]


@pytest.mark.parametrize("metric", ["euclidean", "manhattan"])
@pytest.mark.parametrize("k", [3, 5, 7])
def test_same_answers_as_sklearn(data, metric, k):
    X, y, new = data
    scaler = MinMaxScaler().fit(X)
    theirs = KNeighborsClassifier(k, metric=metric).fit(scaler.transform(X), y)
    ours = KNNClassifier(k, metric).fit(X, y)
    assert (ours.predict(new) == theirs.predict(scaler.transform(new))).all()


def test_fewer_votes_warns_more(data):
    X, y, new = data
    assert (KNNClassifier(7, min_votes=2).fit(X, y).predict(new).sum()
            >= KNNClassifier(7).fit(X, y).predict(new).sum())


def test_metrics():
    result = classification_metrics([1, 1, 1, 0], [1, 0, 0, 1])
    assert (result["tp"], result["fn"], result["fp"], result["tn"]) == (1, 2, 1, 0)
    assert result["recall"] == pytest.approx(1 / 3)
    assert classification_metrics([1, 0], [0, 0])["precision"] == 0


def test_save_and_load(data, tmp_path):
    X, y, new = data
    model = KNNClassifier(5, "manhattan", 2).fit(X, y)
    save_model(model, tmp_path / "m.joblib")
    assert (load_model(tmp_path / "m.joblib").predict(new) == model.predict(new)).all()


def test_unknown_metric():
    with pytest.raises(ValueError):
        KNNClassifier(3, "cosine")
