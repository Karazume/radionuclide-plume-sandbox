"""HTTP API and static frontend.

Run from the repository root:  uvicorn app.main:app   (then open http://127.0.0.1:8000)
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

import plume_sandbox
from plume_sandbox import PlumeSandboxError

from . import views
from .export_csv import TABLES, build_csv
from .schemas import ScenarioRequest

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"

app = FastAPI(title="Radionuclide Plume Sandbox", version=plume_sandbox.__version__,
              description=views.DISCLAIMER)


@app.exception_handler(PlumeSandboxError)
async def domain_error(_: Request, exc: PlumeSandboxError) -> JSONResponse:
    # Invalid or unsupported scenario inputs, or a value without a verified source.
    return JSONResponse(status_code=422, content={"error": type(exc).__name__,
                                                  "detail": str(exc)})


@app.get("/api/meta")
def get_meta() -> dict:
    return views.meta()


@app.post("/api/scenario")
def post_scenario(req: ScenarioRequest) -> dict:
    return views.compute(req)


@app.post("/api/export/{table}.csv")
def post_export(table: str, req: ScenarioRequest) -> Response:
    if table not in TABLES:
        return JSONResponse(status_code=404, content={"detail": f"table must be one of {TABLES}"})
    return Response(build_csv(table, req), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="plume_{table}.csv"'})


app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
