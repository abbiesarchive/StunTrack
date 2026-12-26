"""Clean the raw Excel file -> data/processed/children.csv

Run by hand:  python scripts/prepare_data.py
Prints how many rows each step removes, so we can explain it in the report.
"""

import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so `core` can be imported when run as a script

from core.zscore import calculate_haz, load_who_table  # noqa: E402

RAW_PATH = ROOT / "data" / "raw" / "Overall data.xlsx"
OUTPUT_PATH = ROOT / "data" / "processed" / "children.csv"

COLUMNS = {
    "Gender": "sex", "Date of Birth": "birth_date", "District": "district",
    "Public Health Center (Puskesmas)": "puskesmas",
    "Posyandu (Integrated Service Post)": "posyandu",
    "Date of Measurement": "measure_date", "Age (Month)": "age_months",
    "Weight": "weight_kg", "Height": "height_cm", "Z-Score  W/A": "waz",
    "Height for Age": "label", "Z-Score H/A": "haz",
}


def undo_excel_date(value: object) -> float:
    """Excel read "8.2" as the date 8 February. Turn it back into 8.2."""
    if isinstance(value, datetime):
        return value.day + value.month / 10 ** len(str(value.month))
    return pd.to_numeric(value, errors="coerce")


def load_main_block() -> pd.DataFrame:
    """Read the part of the file that contains stunted AND healthy children.

    - Sheets 2021-2023 contain only stunted children.
    - The first rows of 2024 (gender M/F) are also only stunted, and about 94% of
      them appear again in the main part (gender L/P). Keeping both would put the
      same child in the training and the test data.
    """
    data = pd.read_excel(RAW_PATH, sheet_name="2024").rename(columns=COLUMNS)[list(COLUMNS.values())]
    for column in ["sex", "district", "puskesmas", "posyandu", "label"]:
        data[column] = data[column].astype("string").str.replace("\xa0", " ").str.strip()
    data = data[data["sex"].isin(["L", "P"])].copy()
    data["sex"] = data["sex"].map({"L": "M", "P": "F"})  # Laki-laki, Perempuan
    data["district"] = data["district"].replace("TAMATALATEA", "TAMALATEA")
    data["stunted"] = (data["label"] == "Stunted").astype(int)
    data["age_days"] = (data["measure_date"] - data["birth_date"]).dt.days
    # Damaged height z-scores are left empty here and recalculated below.
    data["haz"] = pd.to_numeric(
        data["haz"].map(lambda v: np.nan if isinstance(v, datetime) else v), errors="coerce")
    data["waz"] = data["waz"].map(undo_excel_date).astype(float)
    data["weight_kg"] = data["weight_kg"].map(undo_excel_date).astype(float)
    return data


def clean(data: pd.DataFrame) -> pd.DataFrame:
    """Remove repeated and impossible rows, printing every step."""
    def keep(rows: pd.DataFrame, mask: pd.Series, reason: str) -> pd.DataFrame:
        print(f"  removed {int((~mask).sum()):>5}  {reason}")
        return rows[mask].copy()

    print(f"Main 2024 block: {len(data)} rows")
    grams = data["weight_kg"] > 1000
    data.loc[grams, "weight_kg"] /= 1000
    print(f"  fixed   {int(grams.sum()):>5}  weights typed in grams")

    same = ["sex", "birth_date", "measure_date", "weight_kg", "height_cm", "posyandu"]
    data = keep(data, ~data.duplicated(same), "exact repeats of the same measurement")
    data = keep(data, data["age_days"].ge(0) & data["age_months"].between(0, 60),
                "missing or impossible age")
    data = keep(data, data["height_cm"].between(40, 130), "impossible height")
    data = keep(data, data["weight_kg"].between(1, 40), "impossible or missing weight")

    tables = {sex: load_who_table(sex) for sex in ("M", "F")}
    data["haz_ours"] = [
        calculate_haz(h, s, min(int(d), 1856), table=tables[s])
        for h, s, d in zip(data["height_cm"], data["sex"], data["age_days"])]
    print(f"  filled  {int(data['haz'].isna().sum()):>5}  damaged height z-scores")
    data["haz"] = data["haz"].fillna(data["haz_ours"])
    data = keep(data, data["haz"].between(-6, 6), "z-score outside -6..6 (WHO: a data error)")
    print(f"Result: {len(data)} children, {data['stunted'].mean():.1%} stunted")
    return data


def main() -> None:
    data = clean(load_main_block())
    # Privacy: birth date and posyandu together could identify a child, so they
    # stay in the raw file, which is never committed.
    columns = ["sex", "age_months", "weight_kg", "height_cm", "district", "puskesmas",
               "waz", "haz", "stunted"]
    data[columns].to_csv(OUTPUT_PATH, index=False)
    print(f"Saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
