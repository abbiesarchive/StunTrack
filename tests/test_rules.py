import pytest

from core.rules import classify_status, is_borderline


@pytest.mark.parametrize("haz, status", [
    (-3.01, "severely_stunted"), (-3, "stunted"), (-2.01, "stunted"), (-2, "normal"), (1, "normal")])
def test_status_limits(haz, status):
    assert classify_status(haz) == status


def test_borderline_limits():
    assert is_borderline(-2) and is_borderline(-1.01)
    assert not is_borderline(-1) and not is_borderline(-2.01)