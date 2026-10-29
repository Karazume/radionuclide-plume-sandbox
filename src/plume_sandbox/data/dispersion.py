"""Briggs (1973) dispersion formulas and the model's supported ranges.

Every formula in the source has the form ``sigma = a * x * (1 + b * x) ** p`` with x in metres
and sigma in metres. A purely linear law such as ``0.20x`` is stored as b = 0, p = 0.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SigmaLaw:
    a: float
    b: float  # 1/m
    p: float

    def __call__(self, x_m: np.ndarray) -> np.ndarray:
        return self.a * x_m * (1.0 + self.b * x_m) ** self.p


@dataclass(frozen=True)
class BriggsRow:
    classes: tuple[str, ...]  # Pasquill classes that share this row in the source table
    sigma_y: SigmaLaw
    sigma_z: SigmaLaw


# [HANNA-1982] Table 4.5, p. 30, "Formulas Recommended by Briggs (1973) for sigma_y(x) and
# sigma_z(x)", section "Open-Country Conditions".
RURAL_ROWS = (
    BriggsRow(("A",), SigmaLaw(0.22, 0.0001, -0.5), SigmaLaw(0.20, 0.0, 0.0)),
    BriggsRow(("B",), SigmaLaw(0.16, 0.0001, -0.5), SigmaLaw(0.12, 0.0, 0.0)),
    BriggsRow(("C",), SigmaLaw(0.11, 0.0001, -0.5), SigmaLaw(0.08, 0.0002, -0.5)),
    BriggsRow(("D",), SigmaLaw(0.08, 0.0001, -0.5), SigmaLaw(0.06, 0.0015, -0.5)),
    BriggsRow(("E",), SigmaLaw(0.06, 0.0001, -0.5), SigmaLaw(0.03, 0.0003, -1.0)),
    BriggsRow(("F",), SigmaLaw(0.04, 0.0001, -0.5), SigmaLaw(0.016, 0.0003, -1.0)),
)

# [HANNA-1982] Table 4.5, p. 30, section "Urban Conditions". Classes are grouped exactly as
# in the source (A-B, C, D, E-F).
URBAN_ROWS = (
    BriggsRow(("A", "B"), SigmaLaw(0.32, 0.0004, -0.5), SigmaLaw(0.24, 0.001, 0.5)),
    BriggsRow(("C",), SigmaLaw(0.22, 0.0004, -0.5), SigmaLaw(0.20, 0.0, 0.0)),
    BriggsRow(("D",), SigmaLaw(0.16, 0.0004, -0.5), SigmaLaw(0.14, 0.0003, -0.5)),
    BriggsRow(("E", "F"), SigmaLaw(0.11, 0.0004, -0.5), SigmaLaw(0.08, 0.00015, -0.5)),
)

# Source discrepancy: [ISC3-V2-1999] Table 1-4, p. 1-20, attributes the same urban formulas
# to Briggs via Gifford (1976) and agrees with every entry above except urban E-F sigma_z,
# which it prints as 0.08x(1 + 0.0015x)^-1/2. The original Briggs (1973) report was not
# available to resolve this, so results for urban E and F carry a warning.
ISC3_URBAN_EF_SIGMA_Z = SigmaLaw(0.08, 0.0015, -0.5)
DISCREPANT_ROWS = {("urban", "E"), ("urban", "F")}

# [HANNA-1982] Table 4.5 title: "(10^2 < x < 10^4 m)". The end points are treated as included
# (design choice); outside this range the model returns "unavailable", not a number.
MIN_DISTANCE_M = 100.0
MAX_DISTANCE_M = 10_000.0

# [ISC3-V2-1999] p. 1-5: "The stack height wind speed, us, is not allowed to be less than
# 1.0 m/s." ISC3 raises lower speeds to 1.0 m/s; this package rejects them instead
# (design choice), so a calm-wind case is never silently replaced.
MIN_WIND_SPEED_M_S = 1.0
