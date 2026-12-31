"""Bayesian Network untuk estimasi probabilitas risiko stunting.

Diimplementasikan secara manual menggunakan Inference by Enumeration sesuai
rancangan pada ``docs/cpt_sources.md``:

- BBLR -> Stunting: OR = 2.55 (Titaley et al., 2019)
- IbuPendek -> Stunting: OR = 1.92 (Amriviana et al., 2023)
- WASHTidakAman -> Stunting: OR = 3.47 (Torlesse et al., 2016)
- Baseline Stunting P0 = 0.08 (asumsi kalibrasi)

Ambang batas kategori risiko (``classify_risk_level``):
- ``"rendah"`` : P(Stunting=True) < 0.20
- ``"sedang"`` : 0.20 <= P(Stunting=True) < 0.40
- ``"tinggi"`` : P(Stunting=True) >= 0.40
"""

from itertools import product

NODES: tuple[str, ...] = (
    "PendapatanRendah",
    "IbuPendek",
    "WASHTidakAman",
    "BBLR",
    "Stunting",
)

RISK_FACTORS: tuple[str, ...] = (
    "PendapatanRendah",
    "IbuPendek",
    "WASHTidakAman",
    "BBLR",
)

PARENTS: dict[str, tuple[str, ...]] = {
    "PendapatanRendah": (),
    "IbuPendek": (),
    "WASHTidakAman": ("PendapatanRendah",),
    "BBLR": ("PendapatanRendah", "IbuPendek"),
    "Stunting": ("BBLR", "IbuPendek", "WASHTidakAman"),
}

EDGES: tuple[tuple[str, str], ...] = tuple(
    (parent, child)
    for child, parents in PARENTS.items()
    for parent in parents
)

STUNTING_BASELINE_P0 = 0.08
ODDS_RATIOS: dict[str, float] = {
    "BBLR": 2.55,
    "IbuPendek": 1.92,
    "WASHTidakAman": 3.47,
}

RISK_LOW_MAX = 0.20
RISK_MODERATE_MAX = 0.40


def build_stunting_cpt(
    p0: float = STUNTING_BASELINE_P0,
    odds_ratios: dict[str, float] | None = None,
) -> dict[tuple[bool, bool, bool], dict[bool, float]]:
    """Bangun CPT node Stunting dari baseline P0 dan Odds Ratio."""
    if not 0 < p0 < 1:
        raise ValueError("p0 harus berada di antara 0 dan 1")
    ratios = ODDS_RATIOS if odds_ratios is None else odds_ratios
    base_odds = p0 / (1.0 - p0)

    cpt: dict[tuple[bool, bool, bool], dict[bool, float]] = {}
    for bblr, ibu_pendek, wash in product((False, True), repeat=3):
        odds = base_odds
        if bblr:
            odds *= ratios["BBLR"]
        if ibu_pendek:
            odds *= ratios["IbuPendek"]
        if wash:
            odds *= ratios["WASHTidakAman"]
        p_true = odds / (1.0 + odds)
        cpt[(bblr, ibu_pendek, wash)] = {True: p_true, False: 1.0 - p_true}
    return cpt


CPTS: dict[str, dict[tuple[bool, ...], dict[bool, float]]] = {
    "PendapatanRendah": {
        (): {True: 0.35, False: 0.65},
    },
    "IbuPendek": {
        (): {True: 0.25, False: 0.75},
    },
    "WASHTidakAman": {
        (False,): {True: 0.15, False: 0.85},
        (True,): {True: 0.45, False: 0.55},
    },
    "BBLR": {
        (False, False): {True: 0.04, False: 0.96},
        (False, True): {True: 0.08, False: 0.92},
        (True, False): {True: 0.07, False: 0.93},
        (True, True): {True: 0.14, False: 0.86},
    },
    "Stunting": build_stunting_cpt(),
}


def _validate_node(node: str) -> None:
    if node not in NODES:
        raise ValueError(f"Node tidak dikenal: {node!r}. Pilihan valid: {NODES}")


def _validate_evidence(evidence: dict[str, bool] | None) -> dict[str, bool]:
    if evidence is None:
        return {}
    if not isinstance(evidence, dict):
        raise TypeError("evidence harus berupa dict[str, bool] atau None")
    cleaned: dict[str, bool] = {}
    for key, value in evidence.items():
        _validate_node(key)
        if not isinstance(value, bool):
            raise ValueError(f"Nilai evidence untuk {key!r} harus bool, bukan {type(value).__name__}")
        cleaned[key] = value
    return cleaned


def joint_probability(assignment: dict[str, bool]) -> float:
    """Hitung probabilitas gabungan P(P, I, W, B, S) dari assignment lengkap."""
    if set(assignment.keys()) != set(NODES):
        raise ValueError(f"Assignment harus memuat seluruh node: {NODES}")
    prob = 1.0
    for node in NODES:
        value = assignment[node]
        if not isinstance(value, bool):
            raise ValueError(f"Nilai {node!r} harus bool")
        parent_key = tuple(assignment[parent] for parent in PARENTS[node])
        prob *= CPTS[node][parent_key][value]
    return prob


def enumeration_ask(
    query_var: str,
    evidence: dict[str, bool] | None = None,
) -> dict[bool, float]:
    """Hitung distribusi posterior P(query_var | evidence) via Enumeration."""
    _validate_node(query_var)
    ev = _validate_evidence(evidence)

    if query_var in ev:
        observed = ev[query_var]
        return {True: 1.0 if observed else 0.0, False: 0.0 if observed else 1.0}

    hidden_vars = [node for node in NODES if node != query_var and node not in ev]
    distribution: dict[bool, float] = {}

    for query_val in (True, False):
        total = 0.0
        for hidden_vals in product((False, True), repeat=len(hidden_vars)):
            assignment = dict(ev)
            assignment[query_var] = query_val
            for var, val in zip(hidden_vars, hidden_vals):
                assignment[var] = val
            total += joint_probability(assignment)
        distribution[query_val] = total

    norm = distribution[True] + distribution[False]
    if norm == 0.0:
        raise ValueError("Evidence memiliki probabilitas gabungan 0")
    return {
        True: distribution[True] / norm,
        False: distribution[False] / norm,
    }


def predict_stunting_risk(evidence: dict[str, bool] | None = None) -> float:
    """Predictive query: kembalikan P(Stunting=True | evidence)."""
    return enumeration_ask("Stunting", evidence)[True]


def diagnose_risk_factors(evidence: dict[str, bool] | None = None) -> dict[str, float]:
    """Diagnostic query: kembalikan P(Faktor=True | evidence) untuk tiap faktor risiko."""
    ev = _validate_evidence(evidence)
    return {
        factor: enumeration_ask(factor, ev)[True]
        for factor in RISK_FACTORS
    }


def classify_risk_level(probability: float) -> str:
    """Petakan probabilitas stunting ke kategori risiko: 'rendah', 'sedang', atau 'tinggi'."""
    if not isinstance(probability, (int, float)) or isinstance(probability, bool):
        raise ValueError("probability harus berupa angka antara 0 dan 1")
    if not 0.0 <= probability <= 1.0:
        raise ValueError("probability harus berada pada rentang [0.0, 1.0]")
    if probability < RISK_LOW_MAX:
        return "rendah"
    if probability < RISK_MODERATE_MAX:
        return "sedang"
    return "tinggi"
