import numpy as np
import pytest

from plume_sandbox import UnsupportedInputError, UnverifiedSourceError
from plume_sandbox.dose import (
    default_breathing_rate_m3_s,
    inhalation_coefficient,
    inhalation_dose,
    time_integrated_concentration,
)


def test_units_and_value():
    # 1000 Bq/m3 for 3600 s -> 3.6e6 Bq s/m3; x 2.5e-4 m3/s x 1e-8 Sv/Bq = 9.0e-6 Sv.
    tic = time_integrated_concentration(1000.0, 3600.0)
    assert float(tic) == pytest.approx(3.6e6)
    assert float(inhalation_dose(tic, 2.5e-4, 1e-8)) == pytest.approx(9.0e-6)


@pytest.mark.parametrize("factor", [0.5, 2.0, 10.0])
def test_proportional_to_duration_breathing_rate_and_coefficient(factor):
    base = float(inhalation_dose(time_integrated_concentration(50.0, 600.0), 3e-4, 7e-9))
    t = float(inhalation_dose(time_integrated_concentration(50.0, 600.0 * factor), 3e-4, 7e-9))
    b = float(inhalation_dose(time_integrated_concentration(50.0, 600.0), 3e-4 * factor, 7e-9))
    e = float(inhalation_dose(time_integrated_concentration(50.0, 600.0), 3e-4, 7e-9 * factor))
    for value in (t, b, e):
        assert value == pytest.approx(base * factor, rel=1e-14)


def test_unavailable_stays_unavailable_and_zero_stays_zero():
    d = inhalation_dose(time_integrated_concentration([np.nan, 0.0], 60.0), 3e-4, 7e-9)
    assert np.isnan(d[0]) and d[1] == 0.0


@pytest.mark.parametrize("bad", [0.0, -1.0, np.nan, np.inf])
def test_invalid_duration_breathing_rate_coefficient(bad):
    with pytest.raises(UnsupportedInputError):
        time_integrated_concentration(1.0, bad)
    with pytest.raises(UnsupportedInputError):
        inhalation_dose(1.0, bad, 1e-9)
    with pytest.raises(UnsupportedInputError):
        inhalation_dose(1.0, 3e-4, bad)


def test_default_coefficients_and_breathing_rate():
    assert inhalation_coefficient("I-131").form == "F"
    assert inhalation_coefficient("Cs-137").value_sv_per_bq == 4.6e-9
    assert default_breathing_rate_m3_s() == pytest.approx(22.0 / 86_400.0)


@pytest.mark.parametrize("nuclide, form", [("I-131", "I3"), ("Cs-137", "I2"), ("Sr-90", None)])
def test_missing_coefficient_raises_unverified(nuclide, form):
    with pytest.raises(UnverifiedSourceError):
        inhalation_coefficient(nuclide, form)
