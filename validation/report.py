"""Evaluate the reference cases and sanity checks with plume_sandbox and format the results."""

import math
from dataclasses import dataclass

import numpy as np

from plume_sandbox import decay, dispersion, dose
from plume_sandbox.data.nuclides import DAYS_PER_YEAR, SECONDS_PER_DAY
from plume_sandbox.plume import PlumeInputs, concentration

from .reference_cases import CASES, ReferenceCase


def _lam(nuclide):
    return 0.0 if nuclide is None else decay.decay_constant(decay.get_nuclide(nuclide).half_life_s)


def _conc(i, lam=None):
    lam = _lam(i.get("nuclide")) if lam is None else lam
    inputs = PlumeInputs(i["Q"], i["u"], i["H"], i["stability"], i["setting"], lam)
    c, _ = concentration(i["x_m"], i["y_m"], i["z_m"], inputs)
    return float(c)


def _height_ratio(i):
    def c(h):
        return _conc({**i, "H": h, "Q": 1.0, "y_m": 0.0, "z_m": 0.0, "nuclide": None})
    return c(i["H"]) / c(0.0)


def _decay_ratio(i):
    base = {**i, "Q": 1.0, "H": 0.0, "y_m": 0.0, "z_m": 0.0}
    return _conc(base) / _conc(base, lam=0.0)


def _dose(i):
    c = _conc(i, lam=0.0 if not i["decay"] else None)
    b = dose.default_breathing_rate_m3_s() if i["breathing_rate"] is None else i["breathing_rate"]
    e = dose.inhalation_coefficient(i["nuclide"], i["form"]).value_sv_per_bq
    return float(dose.inhalation_dose(dose.time_integrated_concentration(c, i["duration_s"]), b, e))


def _decay_after_half_life(i):
    t = decay.get_nuclide(i["nuclide"]).half_life_s
    return float(decay.transit_decay_factor(t, decay.decay_constant(t)))


ADAPTERS = {
    "half_life_s": lambda i: decay.get_nuclide(i["nuclide"]).half_life_s,
    "seconds_per_year_rounded": lambda i: float(round(DAYS_PER_YEAR * SECONDS_PER_DAY)),
    "sigma_y": lambda i: float(dispersion.sigma_y(i["x_m"], i["stability"], i["setting"])),
    "sigma_z": lambda i: float(dispersion.sigma_z(i["x_m"], i["stability"], i["setting"])),
    "concentration": _conc,
    "height_ratio": _height_ratio,
    "decay_ratio": _decay_ratio,
    "decay_after_half_life": _decay_after_half_life,
    "dose": _dose,
}


@dataclass(frozen=True)
class ComparisonRow:
    case: ReferenceCase
    model: float
    rel_error: float
    within_tolerance: bool

    @property
    def result(self) -> str:
        if self.case.expect_agreement:
            return "PASS" if self.within_tolerance else "FAIL"
        return "DIFFERS (expected)" if not self.within_tolerance else "UNEXPECTED MATCH"

    @property
    def ok(self) -> bool:
        return self.within_tolerance == self.case.expect_agreement


def compare(case: ReferenceCase) -> ComparisonRow:
    model = ADAPTERS[case.kind](case.inputs)
    rel = abs(model - case.reference) / abs(case.reference) if case.reference else abs(model)
    return ComparisonRow(case, model, rel, rel <= case.rel_tol)


def comparisons() -> list[ComparisonRow]:
    return [compare(c) for c in CASES]


@dataclass(frozen=True)
class SanityRow:
    id: str
    check: str
    conditions: str
    measured: str
    criterion: str
    passed: bool


def sanity_checks() -> list[SanityRow]:
    rows = []

    # S1: with decay disabled and everything else fixed, concentration falls as u rises.
    speeds = [1.0, 2.0, 4.0, 8.0]
    cs = [_conc({"Q": 1.0e6, "u": u, "H": 50.0, "x_m": 1000.0, "y_m": 0.0, "z_m": 0.0,
                 "stability": "D", "setting": "rural", "nuclide": None}) for u in speeds]
    rows.append(SanityRow(
        "S1", "Concentration decreases as wind speed increases (decay off)",
        "rural D, H = 50 m, ground-level centreline x = 1000 m, u = 1, 2, 4, 8 m/s",
        ", ".join(f"{c:.4g}" for c in cs) + " Bq/m3",
        "strictly decreasing", all(a > b for a, b in zip(cs, cs[1:], strict=False))))

    # S2: elevated release has a ground-level maximum inside the sampled range.
    x = np.arange(100.0, 10_000.0 + 1.0, 10.0)
    inputs = PlumeInputs(1.0e6, 3.0, 50.0, "D", "rural", 0.0)
    c, _ = concentration(x, 0.0, 0.0, inputs)
    k = int(np.argmax(c))
    rows.append(SanityRow(
        "S2", "Ground-level concentration from an elevated stack peaks downwind",
        "rural D, H = 50 m, u = 3 m/s, ground-level centreline, x = 100 m to 10 km every 10 m",
        f"peak at x = {x[k]:.0f} m; C(100 m) = {c[0]:.3g}, C(peak) = {c[k]:.3g}, "
        f"C(10 km) = {c[-1]:.3g} Bq/m3",
        "maximum strictly inside the sampled range", 0 < k < len(x) - 1))

    # S3: Cs-137 transit decay is negligible over the whole supported range.
    lam = _lam("Cs-137")
    loss = 1.0 - float(decay.transit_decay_factor(10_000.0 / 1.0, lam))
    rows.append(SanityRow(
        "S3", "Cs-137 transit decay is negligible over short distances",
        "x = 10 km (maximum supported distance), u = 1 m/s (minimum supported speed)",
        f"fractional loss = {loss:.3e}",
        "< 1e-4, far below the 2-significant-figure precision of the dose coefficients",
        loss < 1e-4))

    # S4: crosswind symmetry.
    inputs = PlumeInputs(1.0e6, 3.0, 20.0, "B", "urban", 0.0)
    cp, _ = concentration(1500.0, 120.0, 1.0, inputs)
    cm, _ = concentration(1500.0, -120.0, 1.0, inputs)
    rows.append(SanityRow(
        "S4", "Crosswind symmetry", "urban B, x = 1500 m, y = +/-120 m, z = 1 m",
        f"C(+y) = {float(cp):.6g}, C(-y) = {float(cm):.6g} Bq/m3", "equal", float(cp) == float(cm)))

    # S5: I-131 decays measurably over the same worst case, to show the effect is resolved.
    lam_i = _lam("I-131")
    loss_i = 1.0 - float(decay.transit_decay_factor(10_000.0, lam_i))
    rows.append(SanityRow(
        "S5", "I-131 transit decay for comparison with S3",
        "x = 10 km, u = 1 m/s", f"fractional loss = {loss_i:.3e}",
        "reported only (larger than S3 by the half-life ratio)", math.isfinite(loss_i)))
    return rows


def _fmt(v: float) -> str:
    return f"{v:.6g}"


def to_markdown() -> str:
    lines = [
        "| ID | Category | Quantity | Scenario | Basis | Reference | Model | Unit | Rel. error "
        "| Tolerance | Result |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in comparisons():
        c = r.case
        note = f" ({c.note})" if c.note else ""
        lines.append(
            f"| {c.id} | {c.category} | {c.quantity} | {c.scenario} | {c.basis} | "
            f"{_fmt(c.reference)} | {_fmt(r.model)} | {c.unit} | {r.rel_error:.1e} | "
            f"{c.rel_tol:.0e} | {r.result}{note} |"
        )
    lines += ["", "| ID | Check | Conditions | Measured | Criterion | Result |",
              "|---|---|---|---|---|---|"]
    for s in sanity_checks():
        lines.append(f"| {s.id} | {s.check} | {s.conditions} | {s.measured} | {s.criterion} | "
                     f"{'PASS' if s.passed else 'FAIL'} |")
    return "\n".join(lines)
