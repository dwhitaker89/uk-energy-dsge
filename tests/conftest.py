from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LEVY = REPO / "models" / "levy-reform"
MODEL = LEVY / "uk_energy_dsge.mod"
BASE = LEVY / "base_2025.mod"  # the 2025 base calibration's parameter block (no model block)
PROCESSED = REPO / "data" / "processed" / "calibration"
