"""Lets the tests import `core` and `scripts` from the main folder."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
