"""Checks our enumeration, including against the pgmpy library."""

from itertools import product

import pytest

from core import bayes_net as bn


def test_overall_risk_is_national_prevalence():
    assert bn.query("Stunting", {}) == pytest.approx(0.198, abs=1e-6)
    assert bn.calibrate_baseline(0.3) > bn.BASELINE


def test_all_worlds_add_up_to_one():
    total = sum(bn.joint_probability(dict(zip(bn.NODES, v)), bn.BASELINE)
                for v in product([True, False], repeat=len(bn.NODES)))
    assert total == pytest.approx(1)


def test_every_factor_never_lowers_the_risk():
    nothing = {f: False for f in bn.FACTORS}
    for factor in bn.FACTORS:
        assert bn.stunting_risk(nothing | {factor: True}) >= bn.stunting_risk(nothing)


def test_unknown_is_not_the_same_as_no():
    known = {f: False for f in bn.FACTORS if f != "ShortMother"}
    no = bn.stunting_risk(known | {"ShortMother": False})
    yes = bn.stunting_risk(known | {"ShortMother": True})
    assert no < bn.stunting_risk(known) < yes


def test_probability_table_reproduces_the_odds_ratio():
    none = {f: False for f in bn.FACTORS}
    p = bn.stunting_probability(none | {"LowBirthWeight": True}, 0.1)
    assert (p / (1 - p)) / (0.1 / 0.9) == pytest.approx(bn.OR_LOW_BIRTH_WEIGHT)


def test_rank_causes():
    rows = bn.rank_causes({"LowBirthWeight": True, "ShortMother": False})
    names = [row[0] for row in rows]
    assert names[0] == "LowBirthWeight"      # answered Yes, so listed first
    assert "ShortMother" not in names        # answered No, so not a cause
    assert all(row[3] >= 1 for row in rows)  # every factor becomes more likely


def test_same_answers_as_pgmpy():
    pytest.importorskip("pgmpy")
    from pgmpy.factors.discrete import TabularCPD
    from pgmpy.inference import VariableElimination
    from pgmpy.models import DiscreteBayesianNetwork

    model = DiscreteBayesianNetwork(
        [("LowIncome", "LowBirthWeight")] + [(f, "Stunting") for f in bn.FACTORS])
    # State 0 = False, state 1 = True.
    for node, p in bn.ROOT_PRIORS.items():
        model.add_cpds(TabularCPD(node, 2, [[1 - p], [p]]))
    a, b = bn.P_LBW_IF_NOT, bn.P_LBW_IF_LOW_INCOME
    model.add_cpds(TabularCPD("LowBirthWeight", 2, [[1 - a, 1 - b], [a, b]], ["LowIncome"], [2]))
    yes = [bn.stunting_probability(dict(zip(bn.FACTORS, map(bool, v))), bn.BASELINE)
           for v in product([0, 1], repeat=len(bn.FACTORS))]
    model.add_cpds(TabularCPD("Stunting", 2, [[1 - p for p in yes], yes],
                              bn.FACTORS, [2] * len(bn.FACTORS)))
    assert model.check_model()

    engine = VariableElimination(model)
    cases = [("Stunting", {}), ("Stunting", {"LowBirthWeight": 1, "UntreatedWater": 1}),
             ("LowBirthWeight", {"Stunting": 1}), ("LowIncome", {"Stunting": 1, "ShortMother": 0})]
    for node, evidence in cases:
        theirs = engine.query([node], evidence, show_progress=False).values[1]
        assert bn.query(node, {k: bool(v) for k, v in evidence.items()}) == pytest.approx(theirs)
