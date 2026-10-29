"""Inhalation dose from a steady-state plume.

    D_inh = (time-integrated concentration) * breathing_rate * e_inh

For a plume that is already at steady state, the time-integrated concentration over an
exposure duration T is C_ss * T (Bq s/m^3). D_inh is the committed effective dose (Sv) from
the activity inhaled during T; most of that dose is received after T, over the 50-year
commitment period.
"""

import math

import numpy as np

from .data.inhalation import (
    ADULT_BREATHING_RATE_M3_S,
    ADULT_INHALATION,
    DEFAULT_FORM,
    InhalationCoefficient,
)
from .errors import UnsupportedInputError, UnverifiedSourceError


def inhalation_coefficient(nuclide: str, form: str | None = None) -> InhalationCoefficient:
    """Adult public inhalation coefficient; form defaults to DEFAULT_FORM for the nuclide."""
    form = DEFAULT_FORM.get(nuclide) if form is None else form
    try:
        return ADULT_INHALATION[(nuclide, form)]
    except KeyError:
        raise UnverifiedSourceError(
            f"No verified inhalation coefficient for {nuclide!r} in form {form!r}"
        ) from None


def default_breathing_rate_m3_s() -> float:
    return ADULT_BREATHING_RATE_M3_S


def _positive(name: str, value: float) -> float:
    if not (math.isfinite(value) and value > 0.0):
        raise UnsupportedInputError(f"{name} must be a positive, finite number, got {value!r}")
    return float(value)


def time_integrated_concentration(concentration_bq_m3, duration_s: float) -> np.ndarray:
    """C_ss * T in Bq s/m^3. NaN (unavailable) stays NaN; zero stays zero."""
    return np.asarray(concentration_bq_m3, dtype=float) * _positive("exposure duration", duration_s)


def inhalation_dose(tic_bq_s_m3, breathing_rate_m3_s: float, coefficient_sv_per_bq: float):
    """Committed effective dose in Sv from a time-integrated concentration."""
    b = _positive("breathing rate", breathing_rate_m3_s)
    e = _positive("dose coefficient", coefficient_sv_per_bq)
    return np.asarray(tic_bq_s_m3, dtype=float) * b * e
