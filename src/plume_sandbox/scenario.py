"""One scenario -> every quantity the interface shows, computed from a single set of inputs.

The defaults describe a synthetic, illustrative release (design choices, not a real facility
or a literature value). The display domain is 10 km x 10 km centred on the map origin.
"""

from dataclasses import dataclass, field, replace

import numpy as np

from . import decay, dose, geometry
from .data.inhalation import ENDPOINT
from .dispersion import has_source_discrepancy, row_label
from .errors import UnsupportedInputError
from .plume import STATUS_TEXT, PlumeInputs, Status, concentration

DOMAIN_HALF_WIDTH_M = 5_000.0
GROUND_GRID_SPACING_M = 50.0
PATHWAY = "inhalation"


@dataclass(frozen=True)
class Receptor:
    id: str
    east_m: float
    north_m: float
    height_m: float = 0.0


@dataclass(frozen=True)
class Scenario:
    source_east_m: float = -3_000.0
    source_north_m: float = 0.0
    release_rate_bq_s: float = 1.0e10
    release_height_m: float = 50.0
    wind_speed_m_s: float = 3.0
    wind_from_deg: float = 270.0
    stability: str = "D"
    setting: str = "rural"
    nuclide: str = "I-131"
    form: str | None = None  # None -> DEFAULT_FORM for the nuclide
    exposure_duration_s: float = 3_600.0
    breathing_rate_m3_s: float | None = None  # None -> ICRP reference adult value
    transit_decay: bool = True
    receptors: tuple[Receptor, ...] = field(default_factory=tuple)

    def __post_init__(self):
        ids = [r.id for r in self.receptors]
        if len(ids) != len(set(ids)):
            raise UnsupportedInputError("receptor IDs must be unique")
        # Resolve everything once so an invalid scenario fails before any calculation.
        self.plume_inputs()
        self.coefficient()
        dose.time_integrated_concentration(0.0, self.exposure_duration_s)
        dose.inhalation_dose(0.0, self.breathing_rate(), self.coefficient().value_sv_per_bq)
        geometry.travel_direction_deg(self.wind_from_deg)

    def with_changes(self, **changes) -> "Scenario":
        return replace(self, **changes)

    def coefficient(self) -> dose.InhalationCoefficient:
        return dose.inhalation_coefficient(self.nuclide, self.form)

    def breathing_rate(self) -> float:
        if self.breathing_rate_m3_s is None:
            return dose.default_breathing_rate_m3_s()
        return self.breathing_rate_m3_s

    def decay_constant(self) -> float:
        if not self.transit_decay:
            return 0.0
        return decay.decay_constant(decay.get_nuclide(self.nuclide).half_life_s)

    def plume_inputs(self) -> PlumeInputs:
        return PlumeInputs(
            release_rate_bq_s=self.release_rate_bq_s,
            wind_speed_m_s=self.wind_speed_m_s,
            release_height_m=self.release_height_m,
            stability=self.stability,
            setting=self.setting,
            decay_constant_per_s=self.decay_constant(),
        )


@dataclass(frozen=True)
class PointResults:
    x_m: np.ndarray  # downwind distance from source
    y_m: np.ndarray  # crosswind distance, positive to the left of travel
    z_m: np.ndarray
    concentration_bq_m3: np.ndarray
    tic_bq_s_m3: np.ndarray
    dose_sv: np.ndarray
    status: np.ndarray
    travel_time_s: np.ndarray  # x / u, NaN where x <= 0
    steady_state_reached: np.ndarray  # travel time <= exposure duration


def evaluate_wind_frame(s: Scenario, x_m, y_m, z_m) -> PointResults:
    x, y, z = np.broadcast_arrays(*(np.asarray(v, dtype=float) for v in (x_m, y_m, z_m)))
    c, status = concentration(x, y, z, s.plume_inputs())
    tic = dose.time_integrated_concentration(c, s.exposure_duration_s)
    d = dose.inhalation_dose(tic, s.breathing_rate(), s.coefficient().value_sv_per_bq)
    with np.errstate(invalid="ignore"):
        travel = np.where(x > 0.0, x / s.wind_speed_m_s, np.nan)
        steady = travel <= s.exposure_duration_s
    return PointResults(x, y, z, c, tic, d, status, travel, steady)


def evaluate_map(s: Scenario, east_m, north_m, height_m) -> PointResults:
    x, y = geometry.to_wind_frame(east_m, north_m, s.source_east_m, s.source_north_m,
                                  s.wind_from_deg)
    return evaluate_wind_frame(s, x, y, height_m)


def centreline(s: Scenario, x_m, height_m: float = 0.0) -> PointResults:
    return evaluate_wind_frame(s, x_m, 0.0, height_m)


def crosswind(s: Scenario, x_m: float, y_m, height_m: float = 0.0) -> PointResults:
    return evaluate_wind_frame(s, x_m, y_m, height_m)


def ground_grid(s: Scenario, spacing_m: float = GROUND_GRID_SPACING_M,
                half_width_m: float = DOMAIN_HALF_WIDTH_M, height_m: float = 0.0):
    """Regular map grid over the domain.

    Returns (east axis, north axis, results); result arrays are indexed [north, east].
    """
    n = int(round(2.0 * half_width_m / spacing_m)) + 1
    axis = np.linspace(-half_width_m, half_width_m, n)
    east, north = np.meshgrid(axis, axis)
    return axis, axis, evaluate_map(s, east, north, height_m)


def receptor_rows(s: Scenario) -> list[dict]:
    """One row per receptor with location, distances, concentration, dose and status."""
    if not s.receptors:
        return []
    east = np.array([r.east_m for r in s.receptors])
    north = np.array([r.north_m for r in s.receptors])
    height = np.array([r.height_m for r in s.receptors])
    res = evaluate_map(s, east, north, height)
    horizontal = np.hypot(east - s.source_east_m, north - s.source_north_m)
    rows = []
    for i, r in enumerate(s.receptors):
        code = Status(int(res.status[i]))
        rows.append({
            "id": r.id,
            "east_m": r.east_m,
            "north_m": r.north_m,
            "height_m": r.height_m,
            "downwind_distance_m": float(res.x_m[i]),
            "crosswind_distance_m": float(res.y_m[i]),
            "horizontal_distance_m": float(horizontal[i]),
            "concentration_bq_m3": float(res.concentration_bq_m3[i]),
            "tic_bq_s_m3": float(res.tic_bq_s_m3[i]),
            "dose_sv": float(res.dose_sv[i]),
            "pathway": PATHWAY,
            "status": code.name,
            "status_text": STATUS_TEXT[code],
            "travel_time_s": float(res.travel_time_s[i]),
            "steady_state_reached": bool(res.steady_state_reached[i]),
        })
    return rows


def warnings(s: Scenario) -> list[str]:
    out = []
    if has_source_discrepancy(s.stability, s.setting):
        out.append(
            "Urban E-F sigma_z: Hanna et al. (1982) Table 4.5 and ISC3 Vol. II (1999 draft) "
            "Table 1-4 print different coefficients (0.00015 vs 0.0015). Results use Hanna et "
            "al.; treat urban E/F values as uncertain."
        )
    if s.breathing_rate_m3_s is not None:
        out.append("Breathing rate is a user-entered value, not the ICRP reference value.")
    if not s.transit_decay:
        out.append("Transit decay is switched off.")
    return out


def assumptions(s: Scenario) -> dict:
    """Resolved inputs, units and source IDs, sufficient to reproduce the scenario's results."""
    coeff = s.coefficient()
    nuclide = decay.get_nuclide(s.nuclide)
    return {
        "source_east_m": s.source_east_m,
        "source_north_m": s.source_north_m,
        "release_rate_bq_s": s.release_rate_bq_s,
        "release_height_m": s.release_height_m,
        "plume_rise": "not modelled (effective height = release height)",
        "wind_speed_m_s": s.wind_speed_m_s,
        "wind_from_deg": s.wind_from_deg,
        "wind_convention": "meteorological, direction wind blows from, clockwise from north",
        "plume_travel_toward_deg": geometry.travel_direction_deg(s.wind_from_deg),
        "stability_class": s.stability,
        "setting": s.setting,
        "sigma_source_row": row_label(s.stability, s.setting),
        "sigma_source": "HANNA-1982 Table 4.5 (Briggs 1973), valid 100 m <= x <= 10 km",
        "nuclide": s.nuclide,
        "half_life": f"{nuclide.half_life} {nuclide.half_life_unit}",
        "half_life_s": nuclide.half_life_s,
        "half_life_source": f"{nuclide.source_id}: {nuclide.locator}",
        "transit_decay": s.transit_decay,
        "decay_constant_per_s": s.decay_constant(),
        "progeny": nuclide.progeny_note,
        "exposure_duration_s": s.exposure_duration_s,
        "duration_interpretation": (
            "exposure to an already established steady-state plume for the whole duration; "
            "plume arrival, start-up and shutdown are not modelled"
        ),
        "dose_pathway": PATHWAY,
        "dose_endpoint": ENDPOINT,
        "inhalation_form": coeff.form,
        "inhalation_form_description": coeff.description,
        "dose_coefficient_sv_per_bq": coeff.value_sv_per_bq,
        "dose_coefficient_source": f"{coeff.source_id}: {coeff.locator}",
        "breathing_rate_m3_s": s.breathing_rate(),
        "breathing_rate_source": (
            "user value" if s.breathing_rate_m3_s is not None
            else "ICRP-119 paragraph (5), p. 14: adult 22 m3/day, 24-h average"
        ),
        "terrain": "flat, no buildings or obstacles",
        "wind_field": "uniform speed and direction, steady state",
    }
