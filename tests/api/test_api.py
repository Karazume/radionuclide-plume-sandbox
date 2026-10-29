"""API-to-core contract: values served and exported must equal the core's own results."""

import csv
import math

import numpy as np
import pytest
from app.main import app
from app.views import CENTRELINE_X_M, crosswind_axis
from fastapi.testclient import TestClient

from plume_sandbox import Receptor, Scenario, scenario
from plume_sandbox.plume import Status

client = TestClient(app)

RECEPTORS = [
    {"id": "R1", "east_m": -2000.0, "north_m": 0.0, "height_m": 0.0},
    {"id": "near", "east_m": -2950.0, "north_m": 0.0, "height_m": 0.0},
    {"id": "up", "east_m": -4000.0, "north_m": 10.0, "height_m": 1.5},
]
BODY = {
    "request_id": 7,
    "scenario": {"nuclide": "Cs-137", "form": "M", "stability": "B", "setting": "urban",
                 "wind_from_deg": 250.0, "exposure_duration_s": 1800.0,
                 "receptors": RECEPTORS},
    "views": {"sampling_height_m": 1.5, "crosswind_x_m": 2500.0},
}


def core_scenario() -> Scenario:
    s = {k: v for k, v in BODY["scenario"].items() if k != "receptors"}
    return Scenario(**s, receptors=tuple(Receptor(**r) for r in RECEPTORS))


def as_api(values):
    return [float(v) if math.isfinite(v) else None for v in np.ravel(values)]


def test_meta_lists_sources_limits_and_disclaimer():
    m = client.get("/api/meta").json()
    assert "not a regulatory-grade assessment" in m["disclaimer"]
    assert m["limits"] == {"min_wind_speed_m_s": 1.0, "min_distance_m": 100.0,
                           "max_distance_m": 10_000.0}
    forms = {f["form"]: f for f in m["nuclides"]["I-131"]["forms"]}
    assert forms["F"]["value_sv_per_bq"] == 7.4e-9 and "ICRP-119" in forms["F"]["source"]
    assert set(m["sources"]) >= {"LNHB-I131", "ICRP-119", "HANNA-1982"}


def test_scenario_values_equal_core():
    r = client.post("/api/scenario", json=BODY)
    assert r.status_code == 200
    out = r.json()
    assert out["request_id"] == 7
    s = core_scenario()

    cl = scenario.centreline(s, CENTRELINE_X_M, 1.5)
    assert out["centreline"]["x_m"] == as_api(CENTRELINE_X_M)
    assert out["centreline"]["concentration_bq_m3"] == as_api(cl.concentration_bq_m3)
    assert out["centreline"]["dose_sv"] == as_api(cl.dose_sv)
    assert out["centreline"]["status"] == [int(v) for v in cl.status]

    y = crosswind_axis(s, 2500.0)
    cw = scenario.crosswind(s, 2500.0, y, 1.5)
    assert out["crosswind"]["y_m"] == as_api(y)
    assert out["crosswind"]["concentration_bq_m3"] == as_api(cw.concentration_bq_m3)

    core_rows = scenario.receptor_rows(s)
    for got, want in zip(out["receptors"], core_rows, strict=True):
        for key, value in want.items():
            if isinstance(value, float) and not math.isfinite(value):
                assert got[key] is None
            else:
                assert got[key] == value, key


def test_unavailable_is_null_with_status_and_upwind_is_zero():
    rows = {r["id"]: r for r in client.post("/api/scenario", json=BODY).json()["receptors"]}
    assert rows["near"]["concentration_bq_m3"] is None
    assert rows["near"]["status"] == Status.NEAR_SOURCE.name
    assert rows["up"]["concentration_bq_m3"] == 0.0
    assert rows["up"]["status"] == Status.UPWIND.name
    cl = client.post("/api/scenario", json=BODY).json()["centreline"]
    for c, code in zip(cl["concentration_bq_m3"], cl["status"], strict=True):
        assert (c is None) == (code != Status.OK)


@pytest.mark.parametrize("patch, error", [
    ({"wind_speed_m_s": 0.5}, "UnsupportedInputError"),
    ({"wind_speed_m_s": 0.0}, "UnsupportedInputError"),
    ({"nuclide": "Sr-90"}, "UnverifiedSourceError"),
    ({"form": "I2"}, "UnverifiedSourceError"),  # Cs-137 has no vapour coefficient
    ({"exposure_duration_s": -5}, "UnsupportedInputError"),
])
def test_domain_errors_are_422_with_reason(patch, error):
    body = {**BODY, "scenario": {**BODY["scenario"], **patch}}
    r = client.post("/api/scenario", json=body)
    assert r.status_code == 422
    assert r.json()["error"] == error and r.json()["detail"]


def test_unknown_fields_rejected():
    r = client.post("/api/scenario", json={"scenario": {"plume_rise": True}})
    assert r.status_code == 422


def read_csv(text):
    meta = [line[2:] for line in text.splitlines() if line.startswith("# ")]
    rows = list(csv.DictReader(line for line in text.splitlines() if not line.startswith("#")))
    return meta, rows


def test_receptor_csv_matches_core_and_carries_provenance():
    r = client.post("/api/export/receptors.csv", json=BODY)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    meta, rows = read_csv(r.text)
    text = "\n".join(meta)
    assert "not a regulatory-grade assessment" in text
    assert "dose_coefficient_source: ICRP-119: Table G.1, p. 102, Cs-137 Type M, Adult" in text
    assert "sigma_source: HANNA-1982" in text
    assert "exposure_duration_s: 1800.0" in text
    assert "half_life_source: LNHB-CS137" in text
    for got, want in zip(rows, scenario.receptor_rows(core_scenario()), strict=True):
        assert got["id"] == want["id"]
        for key in ("downwind_distance_m", "concentration_bq_m3", "dose_sv"):
            if math.isfinite(want[key]):
                assert float(got[key]) == want[key]
            else:
                assert got[key] == "" and got["status"] != "OK"


def test_profile_csvs_match_core():
    s = core_scenario()
    _, rows = read_csv(client.post("/api/export/centreline.csv", json=BODY).text)
    cl = scenario.centreline(s, CENTRELINE_X_M, 1.5)
    assert len(rows) == CENTRELINE_X_M.size
    for i in (0, 9, 10, 500, -1):
        want = cl.dose_sv[i]
        got = rows[i]["dose_sv"]
        assert (got == "") if not math.isfinite(want) else (float(got) == want)
    meta, rows = read_csv(client.post("/api/export/crosswind.csv", json=BODY).text)
    assert "crosswind_profile_downwind_distance_m: 2500.0" in meta
    cw = scenario.crosswind(s, 2500.0, crosswind_axis(s, 2500.0), 1.5)
    assert [float(r["concentration_bq_m3"]) for r in rows] == list(cw.concentration_bq_m3)


def test_unknown_export_table_404():
    assert client.post("/api/export/everything.csv", json=BODY).status_code == 404


def test_frontend_served():
    r = client.get("/")
    assert r.status_code == 200 and "Radionuclide Plume Sandbox" in r.text
