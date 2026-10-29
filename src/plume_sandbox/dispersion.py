"""Pasquill-Gifford dispersion widths sigma_y(x) and sigma_z(x) from the Briggs (1973) formulas."""

import numpy as np

from .data.dispersion import (
    DISCREPANT_ROWS,
    MAX_DISTANCE_M,
    MIN_DISTANCE_M,
    RURAL_ROWS,
    URBAN_ROWS,
    BriggsRow,
)
from .errors import UnsupportedInputError

STABILITY_CLASSES = ("A", "B", "C", "D", "E", "F")
SETTINGS = ("rural", "urban")

_ROWS = {"rural": RURAL_ROWS, "urban": URBAN_ROWS}


def briggs_row(stability: str, setting: str) -> BriggsRow:
    """Return the source table row that applies to a stability class and setting."""
    if setting not in _ROWS:
        raise UnsupportedInputError(f"setting must be one of {SETTINGS}, got {setting!r}")
    if stability not in STABILITY_CLASSES:
        raise UnsupportedInputError(
            f"stability must be one of {STABILITY_CLASSES}, got {stability!r}"
        )
    return next(row for row in _ROWS[setting] if stability in row.classes)


def row_label(stability: str, setting: str) -> str:
    """Name of the source row, e.g. 'urban A-B', so grouped classes are visible in outputs."""
    return f"{setting} {'-'.join(briggs_row(stability, setting).classes)}"


def has_source_discrepancy(stability: str, setting: str) -> bool:
    briggs_row(stability, setting)  # validates the arguments
    return (setting, stability) in DISCREPANT_ROWS


def in_supported_range(x_m) -> np.ndarray:
    """True where the downwind distance lies inside the range stated for the formulas."""
    x = np.asarray(x_m, dtype=float)
    return (x >= MIN_DISTANCE_M) & (x <= MAX_DISTANCE_M)


def _positive_distance(x_m) -> np.ndarray:
    x = np.asarray(x_m, dtype=float)
    if not np.all(np.isfinite(x)) or np.any(x <= 0.0):
        raise UnsupportedInputError("sigma formulas are defined only for downwind distance x > 0 m")
    return x


def sigma_y(x_m, stability: str, setting: str) -> np.ndarray:
    """Crosswind dispersion width in metres at downwind distance x_m (metres, x > 0)."""
    return briggs_row(stability, setting).sigma_y(_positive_distance(x_m))


def sigma_z(x_m, stability: str, setting: str) -> np.ndarray:
    """Vertical dispersion width in metres at downwind distance x_m (metres, x > 0)."""
    return briggs_row(stability, setting).sigma_z(_positive_distance(x_m))
