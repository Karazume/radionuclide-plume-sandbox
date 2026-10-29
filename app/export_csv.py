"""CSV exports. Each file starts with '#' metadata lines holding the full resolved scenario,
units and source IDs, then one table. Unavailable values are empty cells, with the reason in
the status column. Read with e.g. pandas.read_csv(path, comment="#").
"""

import csv
import io
from datetime import UTC, datetime

import plume_sandbox
from plume_sandbox import scenario
from plume_sandbox.plume import STATUS_TEXT, Status

from .schemas import ScenarioRequest
from .views import CENTRELINE_X_M, DISCLAIMER, crosswind_axis

TABLES = ("receptors", "centreline", "crosswind")


def _num(v) -> str:
    return "" if v is None or v != v else repr(float(v))  # v != v is True only for NaN


def _header(req: ScenarioRequest, s: scenario.Scenario, table: str) -> list[str]:
    lines = [
        "Radionuclide Plume Sandbox export",
        DISCLAIMER,
        f"table: {table}",
        f"generated_utc: {datetime.now(UTC).isoformat(timespec='seconds')}",
        f"plume_sandbox_version: {plume_sandbox.__version__}",
        f"profile_sampling_height_m: {req.views.sampling_height_m!r}",
    ]
    if table == "crosswind":
        lines.append(f"crosswind_profile_downwind_distance_m: {req.views.crosswind_x_m!r}")
    lines += [f"{k}: {v}" for k, v in scenario.assumptions(s).items()]
    lines += [f"warning: {w}" for w in scenario.warnings(s)]
    return ["# " + line.replace("\n", " ") for line in lines]


def _status(code) -> tuple[str, str]:
    c = Status(int(code))
    return c.name, STATUS_TEXT[c]


def build_csv(table: str, req: ScenarioRequest) -> str:
    if table not in TABLES:
        raise ValueError(f"table must be one of {TABLES}")
    s = req.scenario.to_core()
    h = req.views.sampling_height_m
    buf = io.StringIO()
    buf.write("\n".join(_header(req, s, table)) + "\n")
    w = csv.writer(buf, lineterminator="\n")
    if table == "receptors":
        w.writerow(["id", "east_m", "north_m", "height_m", "downwind_distance_m",
                    "crosswind_distance_m", "horizontal_distance_m", "concentration_bq_m3",
                    "tic_bq_s_m3", "dose_sv", "pathway", "steady_state_reached", "status",
                    "status_text"])
        for r in scenario.receptor_rows(s):
            w.writerow([r["id"], _num(r["east_m"]), _num(r["north_m"]), _num(r["height_m"]),
                        _num(r["downwind_distance_m"]), _num(r["crosswind_distance_m"]),
                        _num(r["horizontal_distance_m"]), _num(r["concentration_bq_m3"]),
                        _num(r["tic_bq_s_m3"]), _num(r["dose_sv"]), r["pathway"],
                        r["steady_state_reached"], r["status"], r["status_text"]])
        return buf.getvalue()
    if table == "centreline":
        res = scenario.centreline(s, CENTRELINE_X_M, h)
        coords = [("downwind_distance_m", CENTRELINE_X_M)]
    else:
        y = crosswind_axis(s, req.views.crosswind_x_m)
        res = scenario.crosswind(s, req.views.crosswind_x_m, y, h)
        coords = [("crosswind_distance_m", y)]
    name, values = coords[0]
    w.writerow([name, "height_m", "concentration_bq_m3", "tic_bq_s_m3", "dose_sv", "pathway",
                "status", "status_text"])
    for i, v in enumerate(values):
        code, text = _status(res.status[i])
        w.writerow([_num(v), _num(h), _num(res.concentration_bq_m3[i]), _num(res.tic_bq_s_m3[i]),
                    _num(res.dose_sv[i]), scenario.PATHWAY, code, text])
    return buf.getvalue()
