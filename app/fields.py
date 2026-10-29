"""Gridded fields and derived display geometry for the 3D view. No physics here: every value
comes from plume_sandbox; this module only samples it on grids and extracts contours and
isosurfaces.

Resolution (design choices, documented in the README):
* Ground grid: 50 m spacing over the 10 km x 10 km domain (201 x 201 points). This is the
  resolution of the heatmap, the dose contours and the exported numbers.
* 3D volume: a plume-aligned box from x = 100 m to 10 km, sampled in plume-scaled
  coordinates (VOLUME_SHAPE) for display isosurfaces only.
* Dose contours are interpolated on the ground grid. Near the source, where the plume is
  narrower than a 50 m cell, contour positions are approximate; receptor and profile values
  are exact point evaluations.

Arrays are sent as base64 little-endian float32 (NaN = unavailable) to keep responses small.
"""

import base64

import contourpy
import numpy as np
from skimage.measure import marching_cubes

from plume_sandbox import Scenario, geometry, scenario
from plume_sandbox.data.dispersion import MAX_DISTANCE_M, MIN_DISTANCE_M
from plume_sandbox.dispersion import sigma_y, sigma_z
from plume_sandbox.plume import Status

from .views import ILLUSTRATIVE_DOSE_LEVELS_MSV

VOLUME_SHAPE = (120, 41, 61)  # (downwind x, crosswind eta, height zeta) samples
ETA_MAX = 4.0  # crosswind half-width in units of sigma_y
ZETA_ABOVE = 4.0  # sigma_z above the highest H / sigma_z
ISOSURFACE_FRACTIONS = (1e-1, 1e-2, 1e-3)  # of the peak concentration in the volume


def b64(values, dtype="<f4") -> str:
    return base64.b64encode(np.ascontiguousarray(values, dtype=dtype).tobytes()).decode("ascii")


def ground_field(s: Scenario) -> dict:
    east, north, res = scenario.ground_grid(s)
    return {
        "east_m": [float(east[0]), float(east[-1]), int(east.size)],
        "north_m": [float(north[0]), float(north[-1]), int(north.size)],
        "height_m": 0.0,
        "layout": "row-major [north, east], north and east ascending",
        "concentration_bq_m3": b64(res.concentration_bq_m3),
        "dose_sv": b64(res.dose_sv),
        "status": b64(res.status, dtype="u1"),
        "max_concentration_bq_m3": _nanmax(res.concentration_bq_m3),
        "max_dose_sv": _nanmax(res.dose_sv),
        "unavailable_cells": int(np.count_nonzero(np.isnan(res.concentration_bq_m3))),
        "_arrays": (east, north, res),  # removed before serialisation
    }


def _nanmax(a) -> float | None:
    finite = a[np.isfinite(a)]
    return float(finite.max()) if finite.size else None


def dose_contours(east, north, dose_sv) -> list[dict]:
    """Illustrative dose contour lines on the ground grid, in map coordinates (m)."""
    dose_msv = np.ma.masked_invalid(dose_sv * 1e3)
    gen = contourpy.contour_generator(east, north, dose_msv, line_type="Separate")
    finite = dose_msv.compressed()
    peak = float(finite.max()) if finite.size else None
    out = []
    for level in ILLUSTRATIVE_DOSE_LEVELS_MSV:
        reached = peak is not None and peak >= level
        lines = gen.lines(level) if reached else []
        out.append({
            "level_msv": level,
            "reached": bool(reached and len(lines) > 0),
            "lines": [b64(line) for line in lines],  # each: [(east, north), ...]
        })
    return out


def isosurfaces(s: Scenario) -> dict:
    """Concentration isosurfaces in a plume-aligned box, returned in map coordinates.

    The volume is sampled in plume-scaled coordinates so the plume is resolved at every
    distance: x log-spaced over the supported range, crosswind y = eta * sigma_y(x) and height
    z = zeta * sigma_z(x). Marching cubes runs in index space; vertices are mapped back to
    metres by linear interpolation of the sample coordinates.
    """
    nx, ny, nz = VOLUME_SHAPE
    x = np.geomspace(MIN_DISTANCE_M, MAX_DISTANCE_M, nx)
    sy = sigma_y(x, s.stability, s.setting)
    sz = sigma_z(x, s.stability, s.setting)
    eta = np.linspace(-ETA_MAX, ETA_MAX, ny)
    zeta = np.linspace(0.0, float(np.max(s.release_height_m / sz)) + ZETA_ABOVE, nz)
    X = np.broadcast_to(x[:, None, None], (nx, ny, nz))
    Y = eta[None, :, None] * sy[:, None, None]
    Z = zeta[None, None, :] * sz[:, None, None]
    res = scenario.evaluate_wind_frame(s, X, Y, Z)
    c = res.concentration_bq_m3
    if not np.all(res.status == Status.OK):  # the box is chosen inside the supported range
        raise RuntimeError("volume grid left the supported range of the sigma formulas")
    peak = float(c.max())
    surfaces = []
    for frac in ISOSURFACE_FRACTIONS:
        level = peak * frac
        if peak <= 0.0 or not (c.min() < level < peak):
            surfaces.append({"fraction_of_peak": frac, "level_bq_m3": level, "vertices": "",
                             "faces": "", "present": False})
            continue
        verts, faces, _, _ = marching_cubes(c, level=level)
        i = np.arange(nx)
        xw = np.interp(verts[:, 0], i, x)
        yw = np.interp(verts[:, 1], np.arange(ny), eta) * np.interp(verts[:, 0], i, sy)
        zw = np.interp(verts[:, 2], np.arange(nz), zeta) * np.interp(verts[:, 0], i, sz)
        e, n = geometry.from_wind_frame(xw, yw, s.source_east_m, s.source_north_m,
                                        s.wind_from_deg)
        surfaces.append({
            "fraction_of_peak": frac,
            "level_bq_m3": level,
            "vertices": b64(np.column_stack([e, n, zw])),  # (east, north, height) per vertex
            "faces": b64(faces, dtype="<u4"),
            "present": True,
        })
    return {
        "peak_concentration_bq_m3": peak,
        "box": {"x_m": [float(x[0]), float(x[-1])], "eta": ETA_MAX,
                "zeta_max": float(zeta[-1]), "shape": list(VOLUME_SHAPE)},
        "surfaces": surfaces,
        "note": ("Display geometry from a plume-scaled 3D grid; levels are fractions of the "
                 "peak concentration in the volume."),
    }


def compute_fields(s: Scenario) -> dict:
    ground = ground_field(s)
    east, north, res = ground.pop("_arrays")
    return {
        "ground": ground,
        "dose_contours": dose_contours(east, north, res.dose_sv),
        "isosurfaces": isosurfaces(s),
        "source": {"east_m": s.source_east_m, "north_m": s.source_north_m,
                   "height_m": s.release_height_m},
        "travel_toward_deg": geometry.travel_direction_deg(s.wind_from_deg),
    }
