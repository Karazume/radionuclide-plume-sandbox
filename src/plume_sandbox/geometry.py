"""Conversion between map coordinates and the plume's wind-aligned frame.

Map frame: ``east`` and ``north`` in metres, z up.
Wind direction follows the meteorological convention: the direction the wind blows FROM,
in degrees clockwise from north (270 = westerly wind). The plume therefore travels toward
``wind_from_deg + 180``.

Wind frame: x is downwind distance from the source along the travel direction; y is
crosswind distance, positive to the left of the travel direction.
"""

import numpy as np

from .errors import UnsupportedInputError


def _check_direction(wind_from_deg: float) -> float:
    if not np.isfinite(wind_from_deg):
        raise UnsupportedInputError("wind direction must be a finite number of degrees")
    return float(wind_from_deg) % 360.0


def travel_direction_deg(wind_from_deg: float) -> float:
    """Compass bearing (degrees clockwise from north) toward which the plume travels."""
    return (_check_direction(wind_from_deg) + 180.0) % 360.0


def travel_unit_vector(wind_from_deg: float) -> tuple[float, float]:
    """(east, north) components of the unit vector along the plume travel direction."""
    bearing = np.radians(travel_direction_deg(wind_from_deg))
    return float(np.sin(bearing)), float(np.cos(bearing))


def to_wind_frame(east_m, north_m, source_east_m: float, source_north_m: float,
                  wind_from_deg: float) -> tuple[np.ndarray, np.ndarray]:
    """Map coordinates -> (downwind x, crosswind y) relative to the source, in metres."""
    ex, ey = travel_unit_vector(wind_from_deg)
    de = np.asarray(east_m, dtype=float) - source_east_m
    dn = np.asarray(north_m, dtype=float) - source_north_m
    x = de * ex + dn * ey
    y = -de * ey + dn * ex  # left-pointing unit vector is (-ey, ex)
    return x, y


def from_wind_frame(x_m, y_m, source_east_m: float, source_north_m: float,
                    wind_from_deg: float) -> tuple[np.ndarray, np.ndarray]:
    """(downwind x, crosswind y) relative to the source -> map (east, north), in metres."""
    ex, ey = travel_unit_vector(wind_from_deg)
    x = np.asarray(x_m, dtype=float)
    y = np.asarray(y_m, dtype=float)
    return source_east_m + x * ex - y * ey, source_north_m + x * ey + y * ex
