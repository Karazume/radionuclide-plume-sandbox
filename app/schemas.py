"""Request models. Physical validation happens in plume_sandbox; these only check types."""

from pydantic import BaseModel, ConfigDict, Field

from plume_sandbox import Receptor, Scenario

_DEFAULT = Scenario()


class ReceptorIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=40)
    east_m: float
    north_m: float
    height_m: float = 0.0


class ScenarioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_east_m: float = _DEFAULT.source_east_m
    source_north_m: float = _DEFAULT.source_north_m
    release_rate_bq_s: float = _DEFAULT.release_rate_bq_s
    release_height_m: float = _DEFAULT.release_height_m
    wind_speed_m_s: float = _DEFAULT.wind_speed_m_s
    wind_from_deg: float = _DEFAULT.wind_from_deg
    stability: str = _DEFAULT.stability
    setting: str = _DEFAULT.setting
    nuclide: str = _DEFAULT.nuclide
    form: str | None = _DEFAULT.form
    exposure_duration_s: float = _DEFAULT.exposure_duration_s
    breathing_rate_m3_s: float | None = _DEFAULT.breathing_rate_m3_s
    transit_decay: bool = _DEFAULT.transit_decay
    receptors: list[ReceptorIn] = Field(default_factory=list, max_length=50)

    def to_core(self) -> Scenario:
        fields = self.model_dump(exclude={"receptors"})
        receptors = tuple(Receptor(**r.model_dump()) for r in self.receptors)
        return Scenario(**fields, receptors=receptors)


class ViewsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sampling_height_m: float = 0.0  # height of the centreline and crosswind profiles
    crosswind_x_m: float = 1000.0  # downwind distance of the crosswind profile
    include_fields: bool = False  # ground grid, dose contours and isosurfaces for the 3D view


class ScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: int | None = None  # echoed back so the client can drop stale responses
    scenario: ScenarioIn = Field(default_factory=ScenarioIn)
    views: ViewsIn = Field(default_factory=ViewsIn)
