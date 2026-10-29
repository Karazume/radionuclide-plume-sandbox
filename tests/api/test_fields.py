"""3D-view fields: gridded values must be the core's; derived geometry must sit where the core
says the field has that value, and point the right way."""

import base64
import time

import numpy as np
import pytest
from app.fields import ISOSURFACE_FRACTIONS, compute_fields
from app.main import app
from fastapi.testclient import TestClient

from plume_sandbox import Scenario, geometry, scenario


def dec(s, dtype="<f4"):
    return np.frombuffer(base64.b64decode(s), dtype=dtype)


@pytest.fixture(scope="module")
def default_fields():
    s = Scenario()
    return s, compute_fields(s)


def test_ground_grid_is_core_grid_at_float32(default_fields):
    s, f = default_fields
    g = f["ground"]
    east, north, res = scenario.ground_grid(s)
    assert g["east_m"] == [east[0], east[-1], east.size]
    shape = (north.size, east.size)
    c = dec(g["concentration_bq_m3"]).reshape(shape)
    np.testing.assert_array_equal(c, res.concentration_bq_m3.astype(np.float32))
    np.testing.assert_array_equal(dec(g["dose_sv"]).reshape(shape), res.dose_sv.astype(np.float32))
    np.testing.assert_array_equal(dec(g["status"], "u1").reshape(shape), res.status)


def test_contour_flags_follow_peak_dose():
    for kw in ({}, {"stability": "F"}, {"release_rate_bq_s": 1.0}):
        s = Scenario(**kw)
        f = compute_fields(s)
        peak_msv = f["ground"]["max_dose_sv"] * 1e3
        for c in f["dose_contours"]:
            assert c["reached"] == (peak_msv >= c["level_msv"]), (kw, c["level_msv"])
            assert c["reached"] == bool(c["lines"])


def test_contour_vertices_lie_on_their_dose_level(default_fields):
    s, f = default_fields
    for c in f["dose_contours"]:
        xy = np.concatenate([dec(line).reshape(-1, 2) for line in c["lines"]]).astype(float)
        x, _ = geometry.to_wind_frame(xy[:, 0], xy[:, 1], s.source_east_m, s.source_north_m,
                                      s.wind_from_deg)
        far = x >= 1000.0  # beyond ~1 km the plume is several grid cells wide
        dose = scenario.evaluate_map(s, xy[far, 0], xy[far, 1], 0.0).dose_sv * 1e3
        assert np.median(np.abs(dose / c["level_msv"] - 1.0)) < 0.05


@pytest.mark.parametrize("kw", [{}, {"stability": "B", "setting": "urban"},
                                {"stability": "A", "release_height_m": 0.0}, {"stability": "F"}])
def test_isosurface_vertices_sit_at_their_level(kw):
    s = Scenario(**kw)
    iso = compute_fields(s)["isosurfaces"]
    assert [x["fraction_of_peak"] for x in iso["surfaces"]] == list(ISOSURFACE_FRACTIONS)
    for sfc in iso["surfaces"]:
        assert sfc["present"]
        peak = iso["peak_concentration_bq_m3"]
        assert sfc["level_bq_m3"] == pytest.approx(sfc["fraction_of_peak"] * peak)
        v = dec(sfc["vertices"]).reshape(-1, 3).astype(float)
        faces = dec(sfc["faces"], "<u4")
        assert faces.max() < len(v) and len(faces) % 3 == 0
        c = scenario.evaluate_map(s, v[:, 0], v[:, 1], v[:, 2]).concentration_bq_m3
        ratio = c / sfc["level_bq_m3"]
        ratio = ratio[np.isfinite(ratio)]  # float32 vertices on the box face may round outside it
        assert abs(np.median(ratio) - 1.0) < 0.10
        assert np.percentile(ratio, 5) > 0.3


@pytest.mark.parametrize("wind_from, axis, sign", [(270.0, 0, +1), (90.0, 0, -1),
                                                   (0.0, 1, -1), (180.0, 1, +1)])
def test_isosurfaces_point_downwind(wind_from, axis, sign):
    s = Scenario(wind_from_deg=wind_from, source_east_m=0.0, source_north_m=0.0)
    v = dec(compute_fields(s)["isosurfaces"]["surfaces"][2]["vertices"]).reshape(-1, 3)
    offset = v[:, axis] * sign
    assert offset.min() >= 99.0 and offset.max() > 9000.0  # 100 m to 10 km downwind
    assert np.abs(v[:, 1 - axis]).max() < offset.max()  # narrower across than along


def test_api_returns_fields_only_when_asked_and_fast_enough():
    client = TestClient(app)
    plain = client.post("/api/scenario", json={}).json()
    assert "fields" not in plain
    t0 = time.perf_counter()
    r = client.post("/api/scenario", json={"views": {"include_fields": True}})
    elapsed = time.perf_counter() - t0
    assert r.status_code == 200 and "fields" in r.json()
    assert elapsed < 3.0  # default resolution must stay interactive (typically ~0.2 s)
