from pathlib import Path

import pytest

from plume_sandbox import UnverifiedSourceError
from plume_sandbox.data import dispersion as dispersion_data
from plume_sandbox.data.inhalation import (
    ADULT_BREATHING_RATE_M3_S,
    ADULT_INHALATION,
    DEFAULT_FORM,
)
from plume_sandbox.data.nuclides import DAYS_PER_YEAR, NUCLIDES, SECONDS_PER_DAY
from plume_sandbox.sources import SOURCES, get_source

REFERENCES_MD = Path(__file__).resolve().parents[1] / "REFERENCES.md"


def test_every_value_cites_a_registered_source():
    for n in NUCLIDES.values():
        assert n.source_id in SOURCES and n.locator
    for c in ADULT_INHALATION.values():
        assert c.source_id in SOURCES and c.locator


def test_register_and_references_md_agree():
    text = REFERENCES_MD.read_text(encoding="utf-8")
    for source_id in SOURCES:
        assert f"`{source_id}`" in text, f"{source_id} missing from REFERENCES.md"


def test_unknown_source_id_raises():
    with pytest.raises(UnverifiedSourceError):
        get_source("NOT-A-SOURCE")


def test_year_convention_matches_bipm_seconds():
    # BIPM-5-V4 prints 365.242 198 d = 31 556 926 s; our day and year constants must agree.
    assert round(DAYS_PER_YEAR * SECONDS_PER_DAY) == 31_556_926


def test_half_life_units_converted_explicitly():
    assert NUCLIDES["I-131"].half_life_unit == "d"
    assert NUCLIDES["I-131"].half_life_s == pytest.approx(693_213.12, rel=1e-12)
    assert NUCLIDES["Cs-137"].half_life_unit == "a"
    assert NUCLIDES["Cs-137"].half_life_s == pytest.approx(947_275_801.88, rel=1e-11)


def test_breathing_rate_is_22_m3_per_day():
    assert ADULT_BREATHING_RATE_M3_S * SECONDS_PER_DAY == pytest.approx(22.0)


def test_default_forms_have_coefficients():
    for nuclide, form in DEFAULT_FORM.items():
        assert (nuclide, form) in ADULT_INHALATION


def test_coefficients_are_effective_inhalation_values_in_plausible_units():
    # Guards against unit slips (e.g. mSv/Bq) rather than checking the values themselves.
    for c in ADULT_INHALATION.values():
        assert 1e-12 < c.value_sv_per_bq < 1e-5


def test_supported_range_and_wind_minimum_are_sourced_values():
    assert dispersion_data.MIN_DISTANCE_M == 100.0
    assert dispersion_data.MAX_DISTANCE_M == 10_000.0
    assert dispersion_data.MIN_WIND_SPEED_M_S == 1.0
