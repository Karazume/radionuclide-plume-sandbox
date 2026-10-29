import numpy as np
import pytest

from plume_sandbox import UnsupportedInputError
from plume_sandbox.geometry import from_wind_frame, to_wind_frame, travel_direction_deg

# (wind from, map offset of a point 1000 m directly downwind of the source)
CARDINALS = [
    (0.0, (0.0, -1000.0)),  # northerly wind -> plume travels south
    (90.0, (-1000.0, 0.0)),  # easterly -> west
    (180.0, (0.0, 1000.0)),  # southerly -> north
    (270.0, (1000.0, 0.0)),  # westerly -> east
]


@pytest.mark.parametrize("wind_from, offset", CARDINALS)
def test_cardinal_directions(wind_from, offset):
    x, y = to_wind_frame(offset[0], offset[1], 0.0, 0.0, wind_from)
    assert float(x) == pytest.approx(1000.0, abs=1e-9)
    assert float(y) == pytest.approx(0.0, abs=1e-9)
    # The opposite point is upwind.
    xu, _ = to_wind_frame(-offset[0], -offset[1], 0.0, 0.0, wind_from)
    assert float(xu) == pytest.approx(-1000.0, abs=1e-9)


def test_crosswind_positive_to_left_of_travel():
    # Westerly wind: plume travels east, so its left is north.
    _, y = to_wind_frame(500.0, 200.0, 0.0, 0.0, 270.0)
    assert float(y) == pytest.approx(200.0)


def test_travel_direction_wraps():
    assert travel_direction_deg(270.0) == 90.0
    assert travel_direction_deg(-90.0) == 90.0
    assert travel_direction_deg(450.0) == 270.0


def test_translation_invariance():
    rng = np.random.default_rng(1)
    e, n = rng.uniform(-5000, 5000, 20), rng.uniform(-5000, 5000, 20)
    x0, y0 = to_wind_frame(e, n, 100.0, -300.0, 237.0)
    x1, y1 = to_wind_frame(e + 1234.0, n - 987.0, 100.0 + 1234.0, -300.0 - 987.0, 237.0)
    np.testing.assert_allclose(x0, x1, atol=1e-9)
    np.testing.assert_allclose(y0, y1, atol=1e-9)


def test_round_trip_and_distance_preserved():
    rng = np.random.default_rng(2)
    e, n = rng.uniform(-5000, 5000, 50), rng.uniform(-5000, 5000, 50)
    x, y = to_wind_frame(e, n, -3000.0, 400.0, 33.0)
    np.testing.assert_allclose(np.hypot(x, y), np.hypot(e + 3000.0, n - 400.0), rtol=1e-12)
    e2, n2 = from_wind_frame(x, y, -3000.0, 400.0, 33.0)
    np.testing.assert_allclose(e2, e, atol=1e-9)
    np.testing.assert_allclose(n2, n, atol=1e-9)


def test_non_finite_direction_rejected():
    with pytest.raises(UnsupportedInputError):
        to_wind_frame(0.0, 0.0, 0.0, 0.0, float("nan"))
