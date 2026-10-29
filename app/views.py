"""Turn plume_sandbox results into JSON-ready views. No physics here.

Unavailable values (NaN in the core) become null; each array has a matching status array, so
the client never has to guess why a value is missing.
"""

import math

import numpy as np

from plume_sandbox import Scenario, scenario
from plume_sandbox.data.dispersion import MAX_DISTANCE_M, MIN_DISTANCE_M, MIN_WIND_SPEED_M_S
from plume_sandbox.data.inhalation import ADULT_INHALATION, DEFAULT_FORM, ENDPOINT
from plume_sandbox.data.nuclides import NUCLIDES
from plume_sandbox.dispersion import SETTINGS, STABILITY_CLASSES, in_supported_range, sigma_y
from plume_sandbox.plume import STATUS_TEXT, Status
from plume_sandbox.sources import SOURCES

from .schemas import ScenarioIn, ScenarioRequest

DISCLAIMER = (
    "Educational demonstration; not a regulatory-grade assessment or emergency-planning tool."
)
# Display choices: centreline sampled every 10 m from 10 m to 10 km (so the unavailable
# near-source region is visible); crosswind profile with 401 points.
CENTRELINE_X_M = np.arange(10.0, 10_000.0 + 1.0, 10.0)
CROSSWIND_POINTS = 401
# Illustrative display levels for dose contours and reference lines (design choice), mSv.
ILLUSTRATIVE_DOSE_LEVELS_MSV = (0.01, 0.1, 1.0)


def clean(values) -> list:
    """Float list with NaN/inf replaced by None (JSON null)."""
    return [float(v) if math.isfinite(v) else None for v in np.ravel(np.asarray(values, float))]


def _clean_row(row: dict) -> dict:
    return {k: (None if isinstance(v, float) and not math.isfinite(v) else v)
            for k, v in row.items()}


def _point_view(res: scenario.PointResults) -> dict:
    return {
        "concentration_bq_m3": clean(res.concentration_bq_m3),
        "tic_bq_s_m3": clean(res.tic_bq_s_m3),
        "dose_sv": clean(res.dose_sv),
        "status": [int(v) for v in np.ravel(res.status)],
    }


def crosswind_axis(s: Scenario, x_m: float) -> np.ndarray:
    """+/- 5 sigma_y (clipped to 200 m .. 5 km) where sigma_y is defined, else +/- 1 km."""
    half = 1000.0
    if x_m > 0.0 and bool(in_supported_range(x_m)):
        half = min(5000.0, max(200.0, 5.0 * float(sigma_y(x_m, s.stability, s.setting))))
    return np.linspace(-half, half, CROSSWIND_POINTS)


def centreline_view(s: Scenario, height_m: float) -> dict:
    res = scenario.centreline(s, CENTRELINE_X_M, height_m)
    return {"x_m": clean(CENTRELINE_X_M), "height_m": height_m, **_point_view(res)}


def crosswind_view(s: Scenario, x_m: float, height_m: float) -> dict:
    y = crosswind_axis(s, x_m)
    res = scenario.crosswind(s, x_m, y, height_m)
    return {"x_m": x_m, "y_m": clean(y), "height_m": height_m, **_point_view(res)}


def receptor_view(s: Scenario) -> list[dict]:
    return [_clean_row(r) for r in scenario.receptor_rows(s)]


def compute(req: ScenarioRequest) -> dict:
    s = req.scenario.to_core()
    h = req.views.sampling_height_m
    out = {
        "request_id": req.request_id,
        "scenario": req.scenario.model_dump(),
        "assumptions": _clean_row(scenario.assumptions(s)),
        "warnings": scenario.warnings(s),
        "centreline": centreline_view(s, h),
        "crosswind": crosswind_view(s, req.views.crosswind_x_m, h),
        "receptors": receptor_view(s),
    }
    if req.views.include_fields:
        from .fields import compute_fields  # imports contourpy / scikit-image only when needed

        out["fields"] = compute_fields(s)
    return out


def meta() -> dict:
    nuclides = {}
    for name, n in NUCLIDES.items():
        forms = [
            {"form": c.form, "description": c.description, "value_sv_per_bq": c.value_sv_per_bq,
             "source": f"{c.source_id}: {c.locator}"}
            for (nuc, _), c in ADULT_INHALATION.items() if nuc == name
        ]
        nuclides[name] = {
            "half_life": n.half_life, "half_life_unit": n.half_life_unit,
            "half_life_s": n.half_life_s, "source": f"{n.source_id}: {n.locator}",
            "progeny_note": n.progeny_note, "forms": forms, "default_form": DEFAULT_FORM[name],
        }
    return {
        "disclaimer": DISCLAIMER,
        "dose_endpoint": ENDPOINT,
        "nuclides": nuclides,
        "stability_classes": list(STABILITY_CLASSES),
        "settings": list(SETTINGS),
        "limits": {
            "min_wind_speed_m_s": MIN_WIND_SPEED_M_S,
            "min_distance_m": MIN_DISTANCE_M,
            "max_distance_m": MAX_DISTANCE_M,
        },
        "domain_half_width_m": scenario.DOMAIN_HALF_WIDTH_M,
        "illustrative_dose_levels_msv": list(ILLUSTRATIVE_DOSE_LEVELS_MSV),
        "status_text": {int(code): text for code, text in STATUS_TEXT.items()},
        "status_names": {int(code): code.name for code in Status},
        "defaults": ScenarioIn().model_dump(),
        "sources": {k: {"citation": v.citation, "url": v.url, "accessed": v.accessed,
                        "notes": v.notes} for k, v in SOURCES.items()},
    }
