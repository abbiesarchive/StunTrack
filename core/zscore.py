"""Height-for-age z-score (HAZ) using the official WHO LMS tables.

HAZ says how many standard deviations a child is above or below the WHO median
height for the same sex and age. Example: HAZ = -2 is much shorter than typical.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REFERENCE_DIR = ROOT / "data" / "reference"
DAYS_PER_MONTH = 30.4375  # WHO's average month length (365.25 / 12)
TWO_YEARS_IN_DAYS = 731   # from this day WHO expects a STANDING height


def load_who_table(sex: str) -> pd.DataFrame:
    """Load the WHO table for 'M' (boy) or 'F' (girl), indexed by age in days."""
    names = {"M": "who_lhfa_boys.csv", "F": "who_lhfa_girls.csv"}
    if sex not in names:
        raise ValueError("sex must be 'M' or 'F'")
    return pd.read_csv(REFERENCE_DIR / names[sex], index_col="day")


def months_to_days(age_months: float) -> int:
    """Convert months to days, for when the birth date is unknown."""
    return round(age_months * DAYS_PER_MONTH)


def adjust_for_position(height_cm: float, age_days: int, position: str | None) -> float:
    """Apply WHO's 0.7 cm correction when a child was measured the "other" way.

    Children under 2 should be measured lying down, older children standing.
    A person is about 0.7 cm longer lying down than standing.
    position: 'lying', 'standing', or None if unknown (then nothing changes).
    """
    if position == "standing" and age_days < TWO_YEARS_IN_DAYS:
        return height_cm + 0.7
    if position == "lying" and age_days >= TWO_YEARS_IN_DAYS:
        return height_cm - 0.7
    return height_cm


def calculate_haz(
    height_cm: float,
    sex: str,
    age_days: int,
    position: str | None = None,
    table: pd.DataFrame | None = None,
) -> float:
    """Return HAZ, rounded to 2 decimals like the WHO software does.

    `table` can be passed in to avoid re-reading the CSV for many children.
    """
    if table is None:
        table = load_who_table(sex)
    if age_days not in table.index:
        raise ValueError("age must be between 0 and 60 months")
    height = adjust_for_position(height_cm, age_days, position)
    row = table.loc[age_days]
    # WHO's LMS formula. For height L is always 1, so this is the same as
    # (height - median) / standard deviation, the formula in our proposal.
    z = ((height / row["M"]) ** row["L"] - 1) / (row["L"] * row["S"])
    return round(float(z), 2)
