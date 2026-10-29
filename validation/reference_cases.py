"""Independent reference values for the core equations.

Each expected value is re-derived here with the standard-library ``math`` module only, from
the cited equations and a separate transcription of the cited coefficients. This module does
not import plume_sandbox.

These are equation-verification checks (the implementation against the cited formulas and
data) and source cross-checks. They are not validation against environmental measurements.
All scenario inputs are synthetic.
"""

import math
from dataclasses import dataclass, field

SECONDS_PER_DAY = 86_400.0
DAYS_PER_YEAR = 365.242198  # BIPM-5-V4 Introduction, PDF p. 12
BIPM_SECONDS_PER_YEAR = 31_556_926  # as printed alongside, same page

HALF_LIFE = {  # LNHB-I131 / LNHB-CS137, p. 1
    "I-131": 8.0233 * SECONDS_PER_DAY,
    "Cs-137": 30.018 * DAYS_PER_YEAR * SECONDS_PER_DAY,
}

# HANNA-1982 Table 4.5, p. 30, transcribed again from the page image: (a, b, p) for
# sigma = a x (1 + b x)^p, x in m. Urban rows are expanded to individual classes.
SIGMA_Y = {
    "rural": {"A": (0.22, 1e-4, -0.5), "B": (0.16, 1e-4, -0.5), "C": (0.11, 1e-4, -0.5),
              "D": (0.08, 1e-4, -0.5), "E": (0.06, 1e-4, -0.5), "F": (0.04, 1e-4, -0.5)},
    "urban": {"A": (0.32, 4e-4, -0.5), "B": (0.32, 4e-4, -0.5), "C": (0.22, 4e-4, -0.5),
              "D": (0.16, 4e-4, -0.5), "E": (0.11, 4e-4, -0.5), "F": (0.11, 4e-4, -0.5)},
}
SIGMA_Z = {
    "rural": {"A": (0.20, 0.0, 0.0), "B": (0.12, 0.0, 0.0), "C": (0.08, 2e-4, -0.5),
              "D": (0.06, 1.5e-3, -0.5), "E": (0.03, 3e-4, -1.0), "F": (0.016, 3e-4, -1.0)},
    "urban": {"A": (0.24, 1e-3, 0.5), "B": (0.24, 1e-3, 0.5), "C": (0.20, 0.0, 0.0),
              "D": (0.14, 3e-4, -0.5), "E": (0.08, 1.5e-4, -0.5), "F": (0.08, 1.5e-4, -0.5)},
}

# ISC3-V2-1999 Tables 1-3 and 1-4, p. 1-20 (urban only), transcribed from that document.
ISC3_URBAN_SIGMA_Y = {"A": (0.32, 4e-4, -0.5), "B": (0.32, 4e-4, -0.5), "C": (0.22, 4e-4, -0.5),
                      "D": (0.16, 4e-4, -0.5), "E": (0.11, 4e-4, -0.5), "F": (0.11, 4e-4, -0.5)}
ISC3_URBAN_SIGMA_Z = {"A": (0.24, 1e-3, 0.5), "B": (0.24, 1e-3, 0.5), "C": (0.20, 0.0, 0.0),
                      "D": (0.14, 3e-4, -0.5), "E": (0.08, 1.5e-3, -0.5),
                      "F": (0.08, 1.5e-3, -0.5)}

# ICRP-119 Table G.1 / H.1 adult values (Sv/Bq) and paragraph (5) daily air intake.
COEFFICIENT = {("I-131", "F"): 7.4e-9, ("Cs-137", "M"): 9.7e-9}
BREATHING_RATE = 22.0 / SECONDS_PER_DAY


def law(coeffs, x):
    a, b, p = coeffs
    return a * x * (1.0 + b * x) ** p


def gaussian_plume(q, u, h, x, y, z, stability, setting, lam=0.0):
    sy = law(SIGMA_Y[setting][stability], x)
    sz = law(SIGMA_Z[setting][stability], x)
    q_eff = q * math.exp(-lam * x / u)
    direct = math.exp(-(z - h) ** 2 / (2.0 * sz * sz))
    image = math.exp(-(z + h) ** 2 / (2.0 * sz * sz))
    return (q_eff / (2.0 * math.pi * u * sy * sz) * math.exp(-y * y / (2.0 * sy * sy))
            * (direct + image))


@dataclass(frozen=True)
class ReferenceCase:
    id: str
    category: str  # "equation verification" or "source cross-check"
    quantity: str
    kind: str  # which model adapter in validation.report evaluates it
    inputs: dict
    scenario: str
    basis: str
    reference: float
    unit: str
    rel_tol: float
    expect_agreement: bool = True
    note: str = ""
    tags: tuple = field(default_factory=tuple)


def _sigma_cases():
    cases = []
    for setting in ("rural", "urban"):
        for cls in "ABCDEF":
            for name, table in (("sigma_y", SIGMA_Y), ("sigma_z", SIGMA_Z)):
                cases.append(ReferenceCase(
                    id=f"SIG-{setting[0].upper()}{cls}-{name[-1]}",
                    category="equation verification",
                    quantity=f"{name}, {setting} {cls}",
                    kind=name,
                    inputs={"x_m": 1000.0, "stability": cls, "setting": setting},
                    scenario="x = 1000 m",
                    basis="HANNA-1982 Table 4.5, hand evaluation",
                    reference=law(table[setting][cls], 1000.0),
                    unit="m",
                    rel_tol=1e-12,
                ))
    for x in (100.0, 10_000.0):
        for name, table in (("sigma_y", SIGMA_Y), ("sigma_z", SIGMA_Z)):
            cases.append(ReferenceCase(
                id=f"SIG-RD-{name[-1]}-{int(x)}",
                category="equation verification",
                quantity=f"{name}, rural D (range end point)",
                kind=name,
                inputs={"x_m": x, "stability": "D", "setting": "rural"},
                scenario=f"x = {x:g} m",
                basis="HANNA-1982 Table 4.5, hand evaluation",
                reference=law(table["rural"]["D"], x),
                unit="m",
                rel_tol=1e-12,
            ))
    for cls in "ABCDEF":
        for name, table in (("sigma_y", ISC3_URBAN_SIGMA_Y), ("sigma_z", ISC3_URBAN_SIGMA_Z)):
            agrees = not (name == "sigma_z" and cls in "EF")
            cases.append(ReferenceCase(
                id=f"XC-U{cls}-{name[-1]}",
                category="source cross-check",
                quantity=f"{name}, urban {cls}",
                kind=name,
                inputs={"x_m": 1000.0, "stability": cls, "setting": "urban"},
                scenario="x = 1000 m",
                basis="ISC3-V2-1999 Tables 1-3/1-4 vs HANNA-1982 Table 4.5",
                reference=law(table[cls], 1000.0),
                unit="m",
                rel_tol=1e-12,
                expect_agreement=agrees,
                note="" if agrees else "documented source discrepancy (0.0015 vs 0.00015)",
            ))
    return cases


def _plume_and_dose_cases():
    lam_cs = math.log(2.0) / HALF_LIFE["Cs-137"]
    c_pl1 = gaussian_plume(1.0e6, 2.0, 0.0, 1000.0, 0.0, 0.0, "D", "rural")
    sz_c2000 = law(SIGMA_Z["rural"]["C"], 2000.0)
    return [
        ReferenceCase(
            "HL-1", "equation verification", "I-131 half-life in seconds", "half_life_s",
            {"nuclide": "I-131"}, "unit conversion",
            "LNHB-I131: 8.0233 d x 86 400 s/d", HALF_LIFE["I-131"], "s", 1e-12),
        ReferenceCase(
            "HL-2", "equation verification", "Cs-137 half-life in seconds", "half_life_s",
            {"nuclide": "Cs-137"}, "unit conversion",
            "LNHB-CS137: 30.018 a x 365.242198 d/a x 86 400 s/d", HALF_LIFE["Cs-137"], "s", 1e-12),
        ReferenceCase(
            "HL-3", "source cross-check", "seconds per year, rounded", "seconds_per_year_rounded",
            {}, "unit convention", "BIPM-5-V4: '365.242 198 days = 31 556 926 seconds'",
            float(BIPM_SECONDS_PER_YEAR), "s", 0.0),
        ReferenceCase(
            "PL-1", "equation verification", "ground-level centreline concentration",
            "concentration",
            {"Q": 1.0e6, "u": 2.0, "H": 0.0, "x_m": 1000.0, "y_m": 0.0, "z_m": 0.0,
             "stability": "D", "setting": "rural", "nuclide": None},
            "Q = 1e6 Bq/s, u = 2 m/s, H = 0, rural D, (1000, 0, 0) m, no decay",
            "Gaussian plume with reflection; reduces to Q / (pi u sy sz)", c_pl1, "Bq/m3", 1e-12),
        ReferenceCase(
            "PL-2", "equation verification", "elevated, off-axis concentration", "concentration",
            {"Q": 1.0e6, "u": 5.0, "H": 60.0, "x_m": 2000.0, "y_m": 150.0, "z_m": 10.0,
             "stability": "C", "setting": "rural", "nuclide": None},
            "Q = 1e6 Bq/s, u = 5 m/s, H = 60 m, rural C, (2000, 150, 10) m, no decay",
            "Gaussian plume with reflection, both vertical terms",
            gaussian_plume(1.0e6, 5.0, 60.0, 2000.0, 150.0, 10.0, "C", "rural"), "Bq/m3", 1e-12),
        ReferenceCase(
            "PL-3", "equation verification", "urban concentration (grouped class A-B)",
            "concentration",
            {"Q": 1.0e8, "u": 3.0, "H": 30.0, "x_m": 800.0, "y_m": -40.0, "z_m": 2.0,
             "stability": "B", "setting": "urban", "nuclide": None},
            "Q = 1e8 Bq/s, u = 3 m/s, H = 30 m, urban B, (800, -40, 2) m, no decay",
            "Gaussian plume with reflection",
            gaussian_plume(1.0e8, 3.0, 30.0, 800.0, -40.0, 2.0, "B", "urban"), "Bq/m3", 1e-12),
        ReferenceCase(
            "PL-4", "equation verification", "ground reflection: C(H=60 m) / C(H=0) at z = 0",
            "height_ratio",
            {"x_m": 2000.0, "H": 60.0, "u": 5.0, "stability": "C", "setting": "rural"},
            "rural C, x = 2000 m, y = z = 0",
            "ratio = exp(-H^2 / (2 sz^2)) with both reflection terms equal at z = 0",
            math.exp(-60.0**2 / (2.0 * sz_c2000**2)), "-", 1e-12),
        ReferenceCase(
            "DEC-1", "equation verification", "I-131 decay factor after one half-life",
            "decay_after_half_life", {"nuclide": "I-131"}, "travel time = T1/2",
            "exp(-ln 2) = 0.5", 0.5, "-", 1e-12),
        ReferenceCase(
            "DEC-2", "equation verification", "Cs-137 transit-decay factor in plume",
            "decay_ratio",
            {"x_m": 5000.0, "u": 1.0, "nuclide": "Cs-137", "stability": "D", "setting": "rural"},
            "C(decay)/C(no decay) at x = 5000 m, u = 1 m/s",
            "exp(-lambda x / u), lambda from LNHB-CS137 and BIPM-5-V4",
            math.exp(-lam_cs * 5000.0 / 1.0), "-", 1e-12),
        ReferenceCase(
            "DOSE-1", "equation verification", "I-131 inhalation dose at PL-1 point", "dose",
            {"Q": 1.0e6, "u": 2.0, "H": 0.0, "x_m": 1000.0, "y_m": 0.0, "z_m": 0.0,
             "stability": "D", "setting": "rural", "nuclide": "I-131", "form": "F",
             "decay": False, "duration_s": 3600.0, "breathing_rate": None},
            "PL-1 point, I-131 Type F, T = 3600 s, ICRP adult breathing rate",
            "D = C T B e; ICRP-119 Table G.1 e = 7.4e-9 Sv/Bq, B = 22 m3/d",
            c_pl1 * 3600.0 * BREATHING_RATE * COEFFICIENT[("I-131", "F")], "Sv", 1e-12),
        ReferenceCase(
            "DOSE-2", "equation verification", "Cs-137 dose, user breathing rate", "dose",
            {"Q": 1.0e6, "u": 2.0, "H": 0.0, "x_m": 1000.0, "y_m": 0.0, "z_m": 0.0,
             "stability": "D", "setting": "rural", "nuclide": "Cs-137", "form": "M",
             "decay": False, "duration_s": 600.0, "breathing_rate": 3.0e-4},
            "PL-1 point, Cs-137 Type M, T = 600 s, B = 3.0e-4 m3/s (user value)",
            "D = C T B e; ICRP-119 Table G.1 e = 9.7e-9 Sv/Bq",
            c_pl1 * 600.0 * 3.0e-4 * COEFFICIENT[("Cs-137", "M")], "Sv", 1e-12),
    ]


CASES: list[ReferenceCase] = _plume_and_dose_cases() + _sigma_cases()
