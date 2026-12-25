import pytest

from core.rules import build_facts, classify_status, forward_chain, is_borderline, risk_level


@pytest.mark.parametrize("haz, status", [
    (-3.01, "severely_stunted"), (-3, "stunted"), (-2.01, "stunted"), (-2, "normal"), (1, "normal")])
def test_status_limits(haz, status):
    assert classify_status(haz) == status


def test_borderline_limits():
    assert is_borderline(-2) and is_borderline(-1.01)
    assert not is_borderline(-1) and not is_borderline(-2.01)


def test_risk_levels():
    assert [risk_level(p) for p in (0.1, 0.198, 0.4)] == ["low", "medium", "high"]


def test_forward_chain_needs_two_steps():
    # severely_stunted -> is_stunted -> refer_to_puskesmas
    assert {"refer_to_puskesmas", "refer_urgently"} <= forward_chain({"severely_stunted"})


def test_normal_child_with_high_risk():
    result = forward_chain(build_facts(-1.5, 0.6, knn_warning=False))
    assert {"nutrition_counselling", "home_visit", "remeasure_1_month"} <= result
    assert "refer_to_puskesmas" not in result
