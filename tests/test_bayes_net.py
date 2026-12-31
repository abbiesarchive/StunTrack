from itertools import product

import pytest

from core.bayes_net import (
    CPTS,
    EDGES,
    NODES,
    PARENTS,
    RISK_FACTORS,
    classify_risk_level,
    diagnose_risk_factors,
    enumeration_ask,
    predict_stunting_risk,
)


_PGMPY_UNAVAILABLE_REASON: str | None = None
_PGMPY_INFER = None


def _get_pgmpy_inference():
    global _PGMPY_UNAVAILABLE_REASON, _PGMPY_INFER
    if _PGMPY_INFER is not None:
        return _PGMPY_INFER
    if _PGMPY_UNAVAILABLE_REASON is not None:
        pytest.skip(_PGMPY_UNAVAILABLE_REASON)

    try:
        try:
            from pgmpy.models import DiscreteBayesianNetwork as PgmpyBN
        except ImportError:
            from pgmpy.models import BayesianNetwork as PgmpyBN
        from pgmpy.factors.discrete import TabularCPD
        from pgmpy.inference import VariableElimination
    except (ImportError, OSError) as exc:
        _PGMPY_UNAVAILABLE_REASON = f"pgmpy/PyTorch tidak dapat diimpor di environment ini: {exc}"
        pytest.skip(_PGMPY_UNAVAILABLE_REASON)

    model = PgmpyBN(list(EDGES))
    cpds = []
    for node in NODES:
        parents = list(PARENTS[node])
        combos = list(product((False, True), repeat=len(parents)))
        false_row = [CPTS[node][combo][False] for combo in combos]
        true_row = [CPTS[node][combo][True] for combo in combos]
        state_names = {node: [False, True], **{p: [False, True] for p in parents}}
        cpds.append(
            TabularCPD(
                variable=node,
                variable_card=2,
                values=[false_row, true_row],
                evidence=parents or None,
                evidence_card=[2] * len(parents) if parents else None,
                state_names=state_names,
            )
        )
    model.add_cpds(*cpds)
    assert model.check_model()
    _PGMPY_INFER = VariableElimination(model)
    return _PGMPY_INFER


def test_network_structure():
    assert set(NODES) == {
        "PendapatanRendah",
        "IbuPendek",
        "WASHTidakAman",
        "BBLR",
        "Stunting",
    }
    assert set(EDGES) == {
        ("PendapatanRendah", "WASHTidakAman"),
        ("PendapatanRendah", "BBLR"),
        ("IbuPendek", "BBLR"),
        ("BBLR", "Stunting"),
        ("IbuPendek", "Stunting"),
        ("WASHTidakAman", "Stunting"),
    }


def test_all_cpts_sum_to_one():
    for node, table in CPTS.items():
        expected_combos = 2 ** len(PARENTS[node])
        assert len(table) == expected_combos
        for probs in table.values():
            assert 0.0 <= probs[True] <= 1.0
            assert 0.0 <= probs[False] <= 1.0
            assert probs[True] + probs[False] == pytest.approx(1.0)


def test_predictive_query_without_evidence():
    p_prior = predict_stunting_risk()
    assert 0.08 < p_prior < 0.25
    dist = enumeration_ask("Stunting")
    assert dist[True] == pytest.approx(p_prior)
    assert dist[True] + dist[False] == pytest.approx(1.0)


def test_predictive_query_single_and_multiple_risk_factors():
    p_none = predict_stunting_risk({"BBLR": False, "IbuPendek": False, "WASHTidakAman": False})
    p_ibu = predict_stunting_risk({"BBLR": False, "IbuPendek": True, "WASHTidakAman": False})
    p_bblr = predict_stunting_risk({"BBLR": True, "IbuPendek": False, "WASHTidakAman": False})
    p_wash = predict_stunting_risk({"BBLR": False, "IbuPendek": False, "WASHTidakAman": True})
    p_all = predict_stunting_risk({"BBLR": True, "IbuPendek": True, "WASHTidakAman": True})

    assert p_none == pytest.approx(0.08)
    assert p_none < p_ibu < p_bblr < p_wash < p_all
    assert p_all == pytest.approx(0.596337, abs=1e-5)


def test_predictive_query_partial_evidence():
    p_low_income = predict_stunting_risk({"PendapatanRendah": True})
    p_high_income = predict_stunting_risk({"PendapatanRendah": False})
    assert p_low_income > p_high_income


def test_diagnostic_query():
    prior = diagnose_risk_factors()
    post_stunted = diagnose_risk_factors({"Stunting": True})
    post_healthy = diagnose_risk_factors({"Stunting": False})

    for factor in RISK_FACTORS:
        assert post_stunted[factor] > prior[factor] > post_healthy[factor]

    # Jika evidence sudah diketahui, probabilitas faktor tersebut harus 1.0
    post_partial = diagnose_risk_factors({"Stunting": True, "BBLR": True})
    assert post_partial["BBLR"] == pytest.approx(1.0)


@pytest.mark.parametrize(
    "prob, expected",
    [(0.08, "rendah"), (0.199, "rendah"), (0.20, "sedang"), (0.399, "sedang"), (0.40, "tinggi"), (0.75, "tinggi")],
)
def test_classify_risk_level(prob, expected):
    assert classify_risk_level(prob) == expected


def test_invalid_inputs():
    with pytest.raises(ValueError):
        enumeration_ask("UnknownNode")
    with pytest.raises(ValueError):
        predict_stunting_risk({"UnknownNode": True})
    with pytest.raises(ValueError):
        predict_stunting_risk({"BBLR": "yes"})  # type: ignore[dict-item]
    with pytest.raises(ValueError):
        predict_stunting_risk({"BBLR": 1})  # type: ignore[dict-item]
    with pytest.raises(ValueError):
        classify_risk_level(-0.01)
    with pytest.raises(ValueError):
        classify_risk_level(1.01)


@pytest.mark.parametrize(
    "query_var, evidence",
    [
        ("Stunting", {}),
        ("Stunting", {"PendapatanRendah": True}),
        ("Stunting", {"BBLR": True, "WASHTidakAman": True}),
        ("Stunting", {"BBLR": True, "IbuPendek": True, "WASHTidakAman": True}),
        ("WASHTidakAman", {"Stunting": True}),
        ("BBLR", {"Stunting": True, "IbuPendek": True}),
        ("PendapatanRendah", {"Stunting": True, "WASHTidakAman": True}),
        ("IbuPendek", {"Stunting": False, "BBLR": True}),
    ],
)
def test_matches_pgmpy_inference(query_var, evidence):
    infer = _get_pgmpy_inference()
    res = infer.query(variables=[query_var], evidence=evidence, show_progress=False)
    expected_true = float(res.values[1])
    actual_true = enumeration_ask(query_var, evidence)[True]
    assert actual_true == pytest.approx(expected_true, abs=1e-6)
