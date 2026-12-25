"""First-order-logic style rules: official status, risk level and advice."""

# National stunting prevalence, SSGI 2024 (see docs/cpt_sources.md).
NATIONAL_PREVALENCE = 0.198


def classify_status(haz: float) -> str:
    """Turn a HAZ into the WHO status. Each `if` is one logic rule.

    HAZ(x) < -3        -> SeverelyStunted(x)
    -3 <= HAZ(x) < -2  -> Stunted(x)
    HAZ(x) >= -2       -> Normal(x)
    """
    if haz < -3:
        return "severely_stunted"
    if haz < -2:
        return "stunted"
    return "normal"


def is_borderline(haz: float) -> bool:
    """True for a normal child close to the limit ("Berisiko": -2 <= HAZ < -1)."""
    return -2 <= haz < -1


def risk_level(probability: float) -> str:
    """Put the Bayesian network's probability into words.

    These cut-offs are OUR design choice, not medical limits: below the national
    average is low, and at least twice the national average is high.
    """
    if probability >= 2 * NATIONAL_PREVALENCE:
        return "high"
    if probability >= NATIONAL_PREVALENCE:
        return "medium"
    return "low"


# Each rule: (facts that must all be true, the new fact we may then add).
RULES: list[tuple[set[str], str]] = [
    ({"severely_stunted"}, "is_stunted"),
    ({"stunted"}, "is_stunted"),
    ({"is_stunted"}, "refer_to_puskesmas"),
    ({"severely_stunted"}, "refer_urgently"),
    ({"borderline", "high_risk"}, "nutrition_counselling"),
    ({"borderline"}, "remeasure_1_month"),
    ({"normal", "high_risk"}, "home_visit"),
    ({"normal", "medium_risk"}, "remeasure_1_month"),
    ({"normal", "knn_warning"}, "remeasure_1_month"),
    ({"normal"}, "routine_posyandu"),
]


def forward_chain(facts: set[str], rules: list[tuple[set[str], str]] = RULES) -> set[str]:
    """Apply Modus Ponens again and again until no new fact appears."""
    known = set(facts)
    changed = True
    while changed:
        changed = False
        for conditions, conclusion in rules:
            if conditions <= known and conclusion not in known:
                known.add(conclusion)
                changed = True
    return known


def build_facts(haz: float, risk_probability: float, knn_warning: bool) -> set[str]:
    """Collect the starting facts about one child from the other AI parts."""
    facts = {classify_status(haz), f"{risk_level(risk_probability)}_risk"}
    if is_borderline(haz):
        facts.add("borderline")
    if knn_warning:
        facts.add("knn_warning")
    return facts
