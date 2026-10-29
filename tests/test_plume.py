import numpy as np
import pytest

from plume_sandbox import PlumeInputs, Status, UnsupportedInputError, concentration

BASE = PlumeInputs(release_rate_bq_s=1.0e6, wind_speed_m_s=3.0, release_height_m=40.0,
                   stability="D", setting="rural")


def test_status_codes_and_values_by_region():
    x = np.array([-500.0, 0.0, 50.0, 100.0, 5000.0, 10_000.0, 12_000.0])
    c, status = concentration(x, 0.0, 0.0, BASE)
    assert status.tolist() == [Status.UPWIND, Status.SOURCE_PLANE, Status.NEAR_SOURCE,
                               Status.OK, Status.OK, Status.OK, Status.BEYOND_RANGE]
    assert c[0] == 0.0  # upwind: model zero
    assert np.isnan(c[1]) and np.isnan(c[2]) and np.isnan(c[6])  # unavailable, not zero
    assert np.all(c[3:6] > 0.0)


def test_zero_release_gives_zero_downwind():
    zero = PlumeInputs(0.0, 3.0, 40.0, "D", "rural")
    c, _ = concentration([500.0, 2000.0], 0.0, 0.0, zero)
    np.testing.assert_array_equal(c, [0.0, 0.0])


def test_linear_in_release_rate():
    pts = (np.array([300.0, 1200.0, 7000.0]), np.array([0.0, 50.0, -200.0]), 1.5)
    c1, _ = concentration(*pts, BASE)
    c7, _ = concentration(*pts, PlumeInputs(7.0e6, 3.0, 40.0, "D", "rural"))
    np.testing.assert_allclose(c7, 7.0 * c1, rtol=1e-14)


def test_crosswind_symmetry():
    y = np.array([10.0, 80.0, 400.0])
    cp, _ = concentration(1500.0, y, 2.0, BASE)
    cm, _ = concentration(1500.0, -y, 2.0, BASE)
    np.testing.assert_array_equal(cp, cm)


def test_scalar_and_vector_agree():
    x = np.array([150.0, 900.0, 4000.0])
    vec, _ = concentration(x, 25.0, 3.0, BASE)
    for xi, vi in zip(x, vec, strict=True):
        ci, _ = concentration(xi, 25.0, 3.0, BASE)
        assert float(ci) == vi


def test_reflection_terms_equal_at_ground():
    # At z = 0 the direct and image terms are equal, so C doubles relative to one term.
    from plume_sandbox.dispersion import sigma_y, sigma_z
    x = 2000.0
    sy, sz = float(sigma_y(x, "D", "rural")), float(sigma_z(x, "D", "rural"))
    one_term = 1.0e6 / (2 * np.pi * 3.0 * sy * sz) * np.exp(-(40.0**2) / (2 * sz**2))
    c, _ = concentration(x, 0.0, 0.0, BASE)
    assert float(c) == pytest.approx(2.0 * one_term, rel=1e-13)


def test_decay_only_reduces_and_disabled_decay_matches_lambda_zero():
    decaying = PlumeInputs(1.0e6, 3.0, 40.0, "D", "rural", decay_constant_per_s=1e-4)
    x = np.array([200.0, 2000.0, 9000.0])
    c0, _ = concentration(x, 0.0, 0.0, BASE)
    c1, _ = concentration(x, 0.0, 0.0, decaying)
    np.testing.assert_allclose(c1 / c0, np.exp(-1e-4 * x / 3.0), rtol=1e-13)


@pytest.mark.parametrize("kwargs, message", [
    ({"wind_speed_m_s": 0.0}, "calm"),
    ({"wind_speed_m_s": -2.0}, "calm"),
    ({"wind_speed_m_s": 0.5}, "minimum"),
    ({"release_height_m": -1.0}, "release height"),
    ({"release_rate_bq_s": -1.0}, "release rate"),
    ({"release_rate_bq_s": float("nan")}, "finite"),
    ({"decay_constant_per_s": -1e-6}, "decay"),
    ({"stability": "G"}, "stability"),
    ({"setting": "suburban"}, "setting"),
])
def test_invalid_inputs_rejected(kwargs, message):
    args = dict(release_rate_bq_s=1.0, wind_speed_m_s=3.0, release_height_m=10.0,
                stability="D", setting="rural") | kwargs
    with pytest.raises(UnsupportedInputError, match=message):
        PlumeInputs(**args)


def test_negative_height_or_non_finite_coordinates_rejected():
    with pytest.raises(UnsupportedInputError):
        concentration(1000.0, 0.0, -1.0, BASE)
    with pytest.raises(UnsupportedInputError):
        concentration(np.nan, 0.0, 0.0, BASE)
