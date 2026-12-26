"""First-order-logic style rules: the official WHO status."""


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


