"""Physical half-lives of the supported radionuclides."""

from dataclasses import dataclass

# 1 d = 86 400 s (the day as used with the SI). Consistent with [BIPM-5-V4], which equates
# 365.242 198 d with 31 556 926 s; tests check that consistency.
SECONDS_PER_DAY = 86_400.0

# [BIPM-5-V4] Introduction (English), PDF p. 12: "1 year = 365.242 198 days = 31 556 926 seconds".
# This is the convention for the unit "a" in the LNHB/DDEP tables.
DAYS_PER_YEAR = 365.242198

_SECONDS_PER_UNIT = {"d": SECONDS_PER_DAY, "a": DAYS_PER_YEAR * SECONDS_PER_DAY}


@dataclass(frozen=True)
class Nuclide:
    name: str
    half_life: float  # as tabulated, in half_life_unit
    half_life_uncertainty: float  # standard uncertainty as printed, in half_life_unit
    half_life_unit: str  # "d" or "a"
    source_id: str
    locator: str
    progeny_note: str

    @property
    def half_life_s(self) -> float:
        return self.half_life * _SECONDS_PER_UNIT[self.half_life_unit]


NUCLIDES: dict[str, Nuclide] = {
    "I-131": Nuclide(
        name="I-131",
        # [LNHB-I131] p. 1, section 2 "Nuclear Data": "T1/2(131I) : 8,0233 (19) d"
        half_life=8.0233,
        half_life_uncertainty=0.0019,
        half_life_unit="d",
        source_id="LNHB-I131",
        locator='p. 1, section 2 Nuclear Data: "T1/2(131I) : 8,0233 (19) d"',
        progeny_note=(
            "Beta-minus decay to Xe-131 levels including the isomer Xe-131m "
            "[LNHB-I131, section 1]. Progeny are not transported by this model."
        ),
    ),
    "Cs-137": Nuclide(
        name="Cs-137",
        # [LNHB-CS137] p. 1, section 2 "Nuclear Data": "T1/2(137Cs) : 30,018 (22) a"
        half_life=30.018,
        half_life_uncertainty=0.022,
        half_life_unit="a",
        source_id="LNHB-CS137",
        locator='p. 1, section 2 Nuclear Data: "T1/2(137Cs) : 30,018 (22) a"',
        progeny_note=(
            "100 % beta-minus decay to Ba-137; 94.57 (26) % of decays feed the 661.657 keV "
            "level (Ba-137m) [LNHB-CS137, sections 1-2]. Progeny are not transported by this "
            "model."
        ),
    ),
}
