import numpy as np
import pytest

from plume_sandbox import UnsupportedInputError
from plume_sandbox.dispersion import (
    STABILITY_CLASSES,
    has_source_discrepancy,
    in_supported_range,
    row_label,
    sigma_y,
    sigma_z,
)

X = np.array([100.0, 300.0, 1000.0, 3000.0, 10_000.0])


@pytest.mark.parametrize("pair", [("A", "B"), ("E", "F")])
def test_urban_source_groupings_are_identical(pair):
    a, b = pair
    np.testing.assert_array_equal(sigma_y(X, a, "urban"), sigma_y(X, b, "urban"))
    np.testing.assert_array_equal(sigma_z(X, a, "urban"), sigma_z(X, b, "urban"))
    assert row_label(a, "urban") == row_label(b, "urban") == f"urban {a}-{b}"


def test_rural_classes_are_separate_rows():
    values = [sigma_y(1000.0, c, "rural") for c in STABILITY_CLASSES]
    assert len(set(np.round(values, 9))) == 6


def test_sigmas_increase_with_distance_and_decrease_with_stability():
    for setting in ("rural", "urban"):
        for c in STABILITY_CLASSES:
            assert np.all(np.diff(sigma_y(X, c, setting)) > 0)
            assert np.all(np.diff(sigma_z(X, c, setting)) > 0)
        sy = [float(sigma_y(1000.0, c, setting)) for c in STABILITY_CLASSES]
        assert all(a >= b for a, b in zip(sy, sy[1:], strict=False))


def test_distance_is_in_metres():
    # Rural D at 1 km: 0.08 * 1000 / sqrt(1.1) = 76.3 m. Kilometres would give ~0.08 m.
    assert sigma_y(1000.0, "D", "rural") == pytest.approx(76.277, rel=1e-4)


def test_scalar_and_vector_agree():
    vec = sigma_z(X, "C", "urban")
    for xi, vi in zip(X, vec, strict=True):
        assert float(sigma_z(xi, "C", "urban")) == vi


@pytest.mark.parametrize("x", [0.0, -5.0, np.nan, np.inf])
def test_non_positive_or_non_finite_distance_rejected(x):
    with pytest.raises(UnsupportedInputError):
        sigma_y(x, "D", "rural")


@pytest.mark.parametrize("args", [("G", "rural"), ("D", "suburban"), ("d", "rural")])
def test_unknown_class_or_setting_rejected(args):
    with pytest.raises(UnsupportedInputError):
        sigma_z(1000.0, *args)


def test_supported_range_includes_end_points_only():
    assert in_supported_range([99.9, 100.0, 5000.0, 10_000.0, 10_000.1]).tolist() == [
        False, True, True, True, False,
    ]


def test_discrepancy_flag_only_for_urban_e_f():
    flagged = {(s, c) for s in ("rural", "urban") for c in STABILITY_CLASSES
               if has_source_discrepancy(c, s)}
    assert flagged == {("urban", "E"), ("urban", "F")}
