import math

import numpy as np
import pytest

from plume_sandbox import Receptor, Scenario, UnsupportedInputError, UnverifiedSourceError
from plume_sandbox.plume import PlumeInputs, concentration
from plume_sandbox.scenario import (
    assumptions,
    centreline,
    crosswind,
    evaluate_map,
    ground_grid,
    receptor_rows,
    warnings,
)


def test_receptor_rows_match_direct_core_calls():
    s = Scenario(receptors=(Receptor("a", -2000.0, 0.0, 0.0), Receptor("b", 0.0, 300.0, 1.5)))
    rows = receptor_rows(s)
    lam = s.decay_constant()
    inputs = PlumeInputs(s.release_rate_bq_s, s.wind_speed_m_s, s.release_height_m,
                         s.stability, s.setting, lam)
    # Westerly wind from source at (-3000, 0): receptor a is 1000 m downwind on the axis.
    c_a, _ = concentration(1000.0, 0.0, 0.0, inputs)
    c_b, _ = concentration(3000.0, 300.0, 1.5, inputs)
    assert rows[0]["concentration_bq_m3"] == pytest.approx(float(c_a), rel=1e-13)
    assert rows[1]["concentration_bq_m3"] == pytest.approx(float(c_b), rel=1e-13)
    expected_dose = float(c_a) * 3600.0 * (22.0 / 86_400.0) * 7.4e-9
    assert rows[0]["dose_sv"] == pytest.approx(expected_dose, rel=1e-12)
    assert rows[1]["crosswind_distance_m"] == pytest.approx(300.0)
    assert rows[1]["horizontal_distance_m"] == pytest.approx(math.hypot(3000.0, 300.0))
    assert rows[0]["pathway"] == "inhalation"


def test_moving_source_and_receptor_together_keeps_results():
    s1 = Scenario(receptors=(Receptor("r", -1500.0, 200.0),))
    s2 = s1.with_changes(source_east_m=-3000.0 + 700.0, source_north_m=-400.0,
                         receptors=(Receptor("r", -1500.0 + 700.0, 200.0 - 400.0),))
    r1, r2 = receptor_rows(s1)[0], receptor_rows(s2)[0]
    for key in ("downwind_distance_m", "crosswind_distance_m", "concentration_bq_m3", "dose_sv"):
        assert r1[key] == pytest.approx(r2[key], rel=1e-12, abs=1e-12)


def test_moving_receptor_changes_result():
    s = Scenario(receptors=(Receptor("r", -2000.0, 0.0),))
    moved = s.with_changes(receptors=(Receptor("r", -2000.0, 400.0),))
    assert receptor_rows(moved)[0]["concentration_bq_m3"] < receptor_rows(s)[0][
        "concentration_bq_m3"]


def test_ground_grid_orientation_follows_wind():
    s = Scenario(wind_from_deg=270.0, source_east_m=-3000.0, source_north_m=0.0)
    east, north, res = ground_grid(s, spacing_m=250.0)
    c = res.concentration_bq_m3
    assert c.shape == (north.size, east.size)
    j_east = int(np.argmin(abs(east - 0.0)))
    j_west = int(np.argmin(abs(east - (-4500.0))))
    i_mid = int(np.argmin(abs(north - 0.0)))
    assert c[i_mid, j_east] > 0.0  # downwind (east of source)
    assert c[i_mid, j_west] == 0.0  # upwind (west of source)
    # Rotating the wind to northerly sends the plume south.
    south = ground_grid(s.with_changes(wind_from_deg=0.0, source_east_m=0.0,
                                       source_north_m=3000.0), spacing_m=250.0)[2]
    i_south = int(np.argmin(abs(north - 0.0)))
    j_mid = int(np.argmin(abs(east - 0.0)))
    assert south.concentration_bq_m3[i_south, j_mid] > 0.0


def test_grid_and_point_evaluation_agree():
    s = Scenario()
    east, north, res = ground_grid(s, spacing_m=500.0)
    i, j = 10, 12
    point = evaluate_map(s, east[j], north[i], 0.0)
    assert float(point.dose_sv) == res.dose_sv[i, j]


def test_profiles_use_the_same_scenario():
    s = Scenario()
    cl = centreline(s, [500.0, 1000.0])
    cw = crosswind(s, 1000.0, [0.0, 100.0])
    assert cl.concentration_bq_m3[1] == cw.concentration_bq_m3[0]
    assert cw.concentration_bq_m3[1] < cw.concentration_bq_m3[0]


def test_steady_state_flag_uses_travel_time():
    s = Scenario(wind_speed_m_s=1.0, exposure_duration_s=1800.0)
    res = centreline(s, [1000.0, 5000.0])
    assert res.travel_time_s.tolist() == [1000.0, 5000.0]
    assert res.steady_state_reached.tolist() == [True, False]


def test_dose_scales_with_duration_through_scenario():
    s = Scenario(receptors=(Receptor("r", -1000.0, 0.0),))
    d1 = receptor_rows(s)[0]["dose_sv"]
    d3 = receptor_rows(s.with_changes(exposure_duration_s=3 * 3600.0))[0]["dose_sv"]
    assert d3 == pytest.approx(3 * d1, rel=1e-13)


def test_invalid_scenarios_fail_early():
    with pytest.raises(UnsupportedInputError):
        Scenario(exposure_duration_s=0.0)
    with pytest.raises(UnsupportedInputError):
        Scenario(breathing_rate_m3_s=-1.0)
    with pytest.raises(UnverifiedSourceError):
        Scenario(nuclide="Sr-90")
    with pytest.raises(UnverifiedSourceError):
        Scenario(form="I2", nuclide="Cs-137")
    with pytest.raises(UnsupportedInputError):
        Scenario(receptors=(Receptor("x", 0, 0), Receptor("x", 1, 1)))
    with pytest.raises(UnsupportedInputError):
        Scenario(wind_speed_m_s=0.0)


def test_warnings_and_assumptions():
    assert warnings(Scenario()) == []
    w = warnings(Scenario(setting="urban", stability="F", breathing_rate_m3_s=3e-4,
                          transit_decay=False))
    assert len(w) == 3 and "Urban E-F" in w[0]
    a = assumptions(Scenario(nuclide="Cs-137", form="S"))
    assert a["dose_coefficient_sv_per_bq"] == 3.9e-8
    assert "ICRP-119" in a["dose_coefficient_source"]
    assert a["sigma_source_row"] == "rural D"
    assert a["half_life_s"] == pytest.approx(947_275_801.88, rel=1e-11)
