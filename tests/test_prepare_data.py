"TESTS 4 DATA CLEANING"

from datetime import datetime
from pathlib import Path

import pandas as pd

from scripts.prepare_data import undo_excel_date

CSV = Path(__file__).resolve().parent.parent / "data" / "processed" / "children.csv"


def test_undo_excel_date():
    assert undo_excel_date(datetime(2025, 2, 8)) == 8.2
    assert undo_excel_date(datetime(2025, 7, 14)) == 14.7
    assert undo_excel_date(12.5) == 12.5
    assert undo_excel_date("12") == 12


def test_clean_file():
    data = pd.read_csv(CSV)
    assert len(data) == 27638
    assert not data[["sex", "age_months", "weight_kg", "height_cm", "haz", "stunted"]].isna().any().any()
    assert "birth_date" not in data and "posyandu" not in data  # privacy
