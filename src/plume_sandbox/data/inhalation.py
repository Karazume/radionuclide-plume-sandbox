"""Inhalation dose coefficients and the reference breathing rate for adult members of the public."""

from dataclasses import dataclass

from .nuclides import SECONDS_PER_DAY

ENDPOINT = (
    "Committed effective dose from inhalation (ICRP Publication 60 methodology), adult member "
    "of the public; integration time 50 years for adults [ICRP-119, Glossary, p. 9]."
)


@dataclass(frozen=True)
class InhalationCoefficient:
    nuclide: str
    form: str  # key used by the API: "F", "M", "S" (particulates) or "I2", "CH3I" (vapours)
    description: str
    value_sv_per_bq: float
    source_id: str
    locator: str


_PARTICULATE = "particulate aerosol, AMAD 1 um, absorption Type {}"

ADULT_INHALATION: dict[tuple[str, str], InhalationCoefficient] = {
    (c.nuclide, c.form): c
    for c in (
        # [ICRP-119] Table G.1 (members of the public, AMAD 1 um), p. 101, row I-131, Adult column
        InhalationCoefficient("I-131", "F", _PARTICULATE.format("F"), 7.4e-9, "ICRP-119",
                              "Table G.1, p. 101, I-131 Type F, Adult"),
        InhalationCoefficient("I-131", "M", _PARTICULATE.format("M"), 2.4e-9, "ICRP-119",
                              "Table G.1, p. 101, I-131 Type M, Adult"),
        InhalationCoefficient("I-131", "S", _PARTICULATE.format("S"), 1.6e-9, "ICRP-119",
                              "Table G.1, p. 101, I-131 Type S, Adult"),
        # [ICRP-119] Table H.1 (soluble or reactive gases and vapours, public), p. 122, Adult column
        InhalationCoefficient("I-131", "I2", "elemental iodine vapour (I2), Type V", 2.0e-8,
                              "ICRP-119", "Table H.1, p. 122, I-131 Type V I2, Adult"),
        InhalationCoefficient("I-131", "CH3I", "methyl iodide vapour (CH3I), Type V", 1.5e-8,
                              "ICRP-119", "Table H.1, p. 122, I-131 Type V CH3I, Adult"),
        # [ICRP-119] Table G.1, p. 102, row Cs-137, Adult column
        InhalationCoefficient("Cs-137", "F", _PARTICULATE.format("F"), 4.6e-9, "ICRP-119",
                              "Table G.1, p. 102, Cs-137 Type F, Adult"),
        InhalationCoefficient("Cs-137", "M", _PARTICULATE.format("M"), 9.7e-9, "ICRP-119",
                              "Table G.1, p. 102, Cs-137 Type M, Adult"),
        InhalationCoefficient("Cs-137", "S", _PARTICULATE.format("S"), 3.9e-8, "ICRP-119",
                              "Table G.1, p. 102, Cs-137 Type S, Adult"),
    )
}

# Design choice, not an ICRP statement about the public: Type F, by analogy with the
# workplace classification in [ICRP-119] Table E.1, p. 67, which lists iodine and caesium
# "All compounds" as Type F. ICRP's default types for the public (Publications 71/72) were
# not accessible for this project.
DEFAULT_FORM: dict[str, str] = {"I-131": "F", "Cs-137": "F"}

# [ICRP-119] paragraph (5), p. 14: "Daily air intake, averaged over a 24-h period, was taken to
# be 2.9, 5.2, 8.7, 15, 20, and 22 m3 for the 3-month-old infant, 1-, 5-, 10-, and 15-year-old
# children, and adult, respectively."
ADULT_DAILY_AIR_INTAKE_M3 = 22.0
ADULT_BREATHING_RATE_M3_S = ADULT_DAILY_AIR_INTAKE_M3 / SECONDS_PER_DAY
