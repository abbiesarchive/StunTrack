import pytest

from core.zscore import adjust_for_position, calculate_haz, load_who_table, months_to_days


def test_median_height_gives_zero():
    # WHO: a newborn boy's median length is 49.8842 cm.
    assert calculate_haz(49.8842, "M", 0) == 0


def test_matches_published_who_values():
    # WHO monthly tables, 24 months: girls -2 SD = 80.0 cm, boys -3 SD = 78.7 cm (lying).
    assert calculate_haz(80.0, "F", 730) == pytest.approx(-2, abs=0.03)
    assert calculate_haz(78.7, "M", 730) == pytest.approx(-3, abs=0.03)


def test_position_correction():
    assert adjust_for_position(80, 400, "standing") == pytest.approx(80.7)
    assert adjust_for_position(90, 900, "lying") == pytest.approx(89.3)
    assert adjust_for_position(80, 400, "lying") == 80
    assert adjust_for_position(80, 400, None) == 80


def test_months_to_days_covers_five_years():
    assert months_to_days(60) in load_who_table("M").index


def test_bad_input_is_refused():
    with pytest.raises(ValueError):
        calculate_haz(80, "M", 3000)
    with pytest.raises(ValueError):
        load_who_table("X")
