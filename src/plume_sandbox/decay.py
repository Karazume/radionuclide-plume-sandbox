"""Radioactive decay during atmospheric transit."""

import math

import numpy as np

from .data.nuclides import NUCLIDES, Nuclide
from .errors import UnsupportedInputError, UnverifiedSourceError


def get_nuclide(name: str) -> Nuclide:
    try:
        return NUCLIDES[name]
    except KeyError:
        raise UnverifiedSourceError(
            f"No verified decay data for {name!r}; supported: {sorted(NUCLIDES)}"
        ) from None


def decay_constant(half_life_s: float) -> float:
    """lambda = ln(2) / T_half, in 1/s."""
    if not (math.isfinite(half_life_s) and half_life_s > 0.0):
        raise UnsupportedInputError("half-life must be a positive, finite number of seconds")
    return math.log(2.0) / half_life_s


def transit_decay_factor(travel_time_s, decay_constant_per_s: float) -> np.ndarray:
    """Fraction of activity remaining after travel_time_s: exp(-lambda * t)."""
    t = np.asarray(travel_time_s, dtype=float)
    if np.any(t < 0.0):
        raise UnsupportedInputError("travel time must be >= 0 s")
    if not (math.isfinite(decay_constant_per_s) and decay_constant_per_s >= 0.0):
        raise UnsupportedInputError("decay constant must be finite and >= 0")
    return np.exp(-decay_constant_per_s * t)
