"""Bayesian network for stunting risk, with our own inference by enumeration.

    LowIncome ---> LowBirthWeight ---+
        |                            |
        +----------------------------+--> Stunting
    ShortMother ---------------------+
    NoExclusiveBreastfeeding --------+
    UnimprovedLatrine --+            |
    UntreatedWater -----+------------+

Every number comes from a paper. The full list is in docs/cpt_sources.md.
"""

from itertools import product

# ---------- Numbers from the literature (docs/cpt_sources.md) ----------
P_LOW_INCOME = 0.254           # IDHS 2017, PMC9654396, Table 1
P_SHORT_MOTHER = 0.528         # Permatasari 2025, Table 2 (< 150 cm)
P_NO_EXCLUSIVE_BF = 0.459      # Torlesse 2016, Table 2 (1 - 0.541)
P_UNIMPROVED_LATRINE = 0.389   # Torlesse 2016, Table 1 (1 - 0.611)
P_UNTREATED_WATER = 0.100      # Torlesse 2016, Table 1 (1 - 0.900)
P_LBW_IF_LOW_INCOME = 0.081    # IDHS 2017, Table 1: 306 / 3,794
P_LBW_IF_NOT = 0.063           # IDHS 2017, Table 1: 700 / 11,124

OR_LOW_BIRTH_WEIGHT = 2.55     # Titaley 2019, Table 2
OR_SHORT_MOTHER = 3.32         # Permatasari 2025, Table 3
OR_NO_EXCLUSIVE_BF = 1.85      # Permatasari 2025, Table 2
OR_LATRINE_AND_WATER = 3.47    # Torlesse 2016, abstract: only when BOTH are bad
OR_LOW_INCOME = 1.43           # Calculated from Titaley 2019, Table 1

TARGET_PREVALENCE = 0.198      # SSGI 2024

ROOT_PRIORS = {
    "LowIncome": P_LOW_INCOME,
    "ShortMother": P_SHORT_MOTHER,
    "NoExclusiveBreastfeeding": P_NO_EXCLUSIVE_BF,
    "UnimprovedLatrine": P_UNIMPROVED_LATRINE,
    "UntreatedWater": P_UNTREATED_WATER,
}
FACTORS = [*ROOT_PRIORS, "LowBirthWeight"]
NODES = [*FACTORS, "Stunting"]


def stunting_probability(factors: dict[str, bool], p0: float) -> float:
    """One row of the Stunting table: P(Stunting | these factors).

    Start from the odds of a child with no risk factor, multiply by the odds ratio
    of each factor that is present, then turn the odds back into a probability.
    Simplification: this assumes factors don't strengthen or weaken each other.
    """
    odds = p0 / (1 - p0)
    if factors["LowBirthWeight"]:
        odds *= OR_LOW_BIRTH_WEIGHT
    if factors["ShortMother"]:
        odds *= OR_SHORT_MOTHER
    if factors["NoExclusiveBreastfeeding"]:
        odds *= OR_NO_EXCLUSIVE_BF
    if factors["LowIncome"]:
        odds *= OR_LOW_INCOME
    if factors["UnimprovedLatrine"] and factors["UntreatedWater"]:
        odds *= OR_LATRINE_AND_WATER
    return odds / (1 + odds)


def joint_probability(world: dict[str, bool], p0: float) -> float:
    """Chain rule: multiply P(node | parents) over all nodes."""
    p = 1.0
    for node, prior in ROOT_PRIORS.items():
        p *= prior if world[node] else 1 - prior
    p_lbw = P_LBW_IF_LOW_INCOME if world["LowIncome"] else P_LBW_IF_NOT
    p *= p_lbw if world["LowBirthWeight"] else 1 - p_lbw
    p_stunting = stunting_probability(world, p0)
    return p * (p_stunting if world["Stunting"] else 1 - p_stunting)


def query(node: str, evidence: dict[str, bool], p0: float | None = None) -> float:
    """P(node = True | evidence), by adding up every possible "world".

    Unanswered questions are simply missing from `evidence`. Both of their values
    are added up, so "don't know" is never treated as "no".
    """
    p0 = BASELINE if p0 is None else p0
    total = {True: 0.0, False: 0.0}
    for values in product([True, False], repeat=len(NODES)):  # 2^7 = 128 worlds
        world = dict(zip(NODES, values))
        if all(world[name] == value for name, value in evidence.items()):
            total[world[node]] += joint_probability(world, p0)
    return total[True] / (total[True] + total[False])


def calibrate_baseline(target: float = TARGET_PREVALENCE) -> float:
    """Find p0 so the network's overall P(Stunting) equals the national rate.

    A higher p0 always gives a higher result, so we can keep halving the interval.
    """
    low, high = 0.0001, target
    for _ in range(40):
        middle = (low + high) / 2
        if query("Stunting", {}, middle) < target:
            low = middle
        else:
            high = middle
    return (low + high) / 2


BASELINE = calibrate_baseline()


def stunting_risk(answers: dict[str, bool]) -> float:
    """Predictive query (cause -> effect): P(Stunting | the family's answers)."""
    return query("Stunting", answers)


def rank_causes(answers: dict[str, bool]) -> list[tuple[str, float, float, float]]:
    """Diagnostic query (effect -> cause): what best explains stunting here?

    For each factor not ruled out by the family, compare its normal probability
    with P(factor | Stunting = True, the OTHER answers). The factor's own answer is
    left out; otherwise its probability would already be 100% and couldn't rise.

    We rank by how many times the ODDS rise. Ranking by plain percentage points
    would favour common factors and hide rare but strong ones (low birth weight).
    Factors answered Yes come first. Returns (factor, before, after, times).
    """
    rows = []
    for factor in FACTORS:
        if answers.get(factor) is False:
            continue
        others = {name: value for name, value in answers.items() if name != factor}
        before = query(factor, others)
        after = query(factor, {**others, "Stunting": True})
        times = (after / (1 - after)) / (before / (1 - before))
        rows.append((factor, before, after, times))
    return sorted(rows, key=lambda row: (answers.get(row[0]) is not True, -row[3]))
