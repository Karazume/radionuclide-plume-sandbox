"""Steady-state Gaussian plume from a continuous point source, with ground reflection.

    C(x, y, z) = Q_eff / (2 pi u sigma_y sigma_z)
                 * exp(-y^2 / (2 sigma_y^2))
                 * [exp(-(z - H)^2 / (2 sigma_z^2)) + exp(-(z + H)^2 / (2 sigma_z^2))]

    Q_eff = Q exp(-lambda x / u)   (decay during transit, applied only downwind, x > 0)

Units: C in Bq/m^3, Q in Bq/s, u in m/s, x, y, z, H and sigmas in m, lambda in 1/s.
H is the release height given by the user; no plume rise is applied.
"""

import math
from dataclasses import dataclass
from enum import IntEnum

import numpy as np

from .data.dispersion import MAX_DISTANCE_M, MIN_DISTANCE_M, MIN_WIND_SPEED_M_S
from .dispersion import briggs_row, sigma_y, sigma_z
from .errors import UnsupportedInputError


class Status(IntEnum):
    OK = 0
    UPWIND = 1  # x < 0: the model's concentration is exactly zero
    SOURCE_PLANE = 2  # x == 0: the formula is singular, so the value is undefined
    NEAR_SOURCE = 3  # 0 < x < 100 m: outside the range stated for the sigma formulas
    BEYOND_RANGE = 4  # x > 10 km: outside the range stated for the sigma formulas


STATUS_TEXT = {
    Status.OK: "ok",
    Status.UPWIND: "upwind: model concentration is zero",
    Status.SOURCE_PLANE: "unavailable: source plane (x = 0), formula undefined",
    Status.NEAR_SOURCE: f"unavailable: x < {MIN_DISTANCE_M:g} m, outside sourced sigma range",
    Status.BEYOND_RANGE: f"unavailable: x > {MAX_DISTANCE_M:g} m, outside sourced sigma range",
}


def _finite(name: str, value: float) -> float:
    if not math.isfinite(value):
        raise UnsupportedInputError(f"{name} must be a finite number, got {value!r}")
    return float(value)


@dataclass(frozen=True)
class PlumeInputs:
    release_rate_bq_s: float
    wind_speed_m_s: float
    release_height_m: float
    stability: str
    setting: str
    decay_constant_per_s: float = 0.0  # 0 disables transit decay

    def __post_init__(self):
        if _finite("release rate", self.release_rate_bq_s) < 0.0:
            raise UnsupportedInputError("release rate must be >= 0 Bq/s")
        u = _finite("wind speed", self.wind_speed_m_s)
        if u <= 0.0:
            raise UnsupportedInputError(
                "wind speed must be > 0 m/s; calm conditions are outside the Gaussian plume model"
            )
        if u < MIN_WIND_SPEED_M_S:
            raise UnsupportedInputError(
                f"wind speed {u:g} m/s is below the supported minimum of "
                f"{MIN_WIND_SPEED_M_S:g} m/s [ISC3-V2-1999, p. 1-5]"
            )
        if _finite("release height", self.release_height_m) < 0.0:
            raise UnsupportedInputError("release height must be >= 0 m above flat ground")
        if _finite("decay constant", self.decay_constant_per_s) < 0.0:
            raise UnsupportedInputError("decay constant must be >= 0 1/s")
        briggs_row(self.stability, self.setting)  # validates stability and setting


def classify(x_m) -> np.ndarray:
    """Status code for each downwind distance."""
    x = np.asarray(x_m, dtype=float)
    status = np.full(x.shape, Status.OK, dtype=np.int8)
    status[x < 0.0] = Status.UPWIND
    status[x == 0.0] = Status.SOURCE_PLANE
    status[(x > 0.0) & (x < MIN_DISTANCE_M)] = Status.NEAR_SOURCE
    status[x > MAX_DISTANCE_M] = Status.BEYOND_RANGE
    return status


def concentration(x_m, y_m, z_m, inputs: PlumeInputs) -> tuple[np.ndarray, np.ndarray]:
    """Activity concentration (Bq/m^3) and status code at wind-frame points.

    Upwind points get exactly 0. Points where the model is undefined or unsupported get NaN;
    their status code says why.
    """
    x, y, z = np.broadcast_arrays(*(np.asarray(v, dtype=float) for v in (x_m, y_m, z_m)))
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y)) and np.all(np.isfinite(z))):
        raise UnsupportedInputError("coordinates must be finite")
    if np.any(z < 0.0):
        raise UnsupportedInputError("height z must be >= 0 m above flat ground")

    status = classify(x)
    c = np.full(x.shape, np.nan)
    c[status == Status.UPWIND] = 0.0

    ok = status == Status.OK
    xo, yo, zo = x[ok], y[ok], z[ok]
    u, h = inputs.wind_speed_m_s, inputs.release_height_m
    sy = sigma_y(xo, inputs.stability, inputs.setting)
    sz = sigma_z(xo, inputs.stability, inputs.setting)
    q_eff = inputs.release_rate_bq_s * np.exp(-inputs.decay_constant_per_s * xo / u)
    vertical = np.exp(-((zo - h) ** 2) / (2.0 * sz**2)) + np.exp(-((zo + h) ** 2) / (2.0 * sz**2))
    c[ok] = q_eff / (2.0 * np.pi * u * sy * sz) * np.exp(-(yo**2) / (2.0 * sy**2)) * vertical
    return c, status
