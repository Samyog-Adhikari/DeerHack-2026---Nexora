from pydantic import BaseModel, Field


class RouteLoadOut(BaseModel):
    conn_id: str
    name: str
    to_zone: str = ""
    baseline_load_pm: float = Field(ge=0)
    plan_load_pm: float = Field(ge=0)
    capacity_pm: float = Field(ge=0)
    baseline_util: float = Field(ge=0)
    plan_util: float = Field(ge=0)
    capacity_label: str = "ASSUMPTION"


class StaffSuggestionOut(BaseModel):
    conn_id: str
    name: str
    arrival_per_min: float = Field(ge=0)
    per_staff_rate_pm: float = Field(gt=0)
    current: int = Field(ge=0)
    needed: int = Field(ge=0)
    delta: int = 0
    evaluated_staff: int = Field(default=3, ge=0)
    capacity_per_min: float = Field(default=0.0, ge=0)
    baseline_service_pm: float = Field(default=0.0, ge=0)
    projected_service_pm: float = Field(default=0.0, ge=0)
    baseline_growth_pm: float = 0.0
    projected_growth_pm: float = 0.0
    capped_by_capacity: bool = False
    label: str = "suggestion for human review"


class QueueChangeOut(BaseModel):
    conn_id: str
    name: str
    zone_id: str
    queue: float = Field(ge=0)
    arrival_per_min: float = Field(ge=0)
    capacity_per_min: float = Field(ge=0)
    baseline_staff: int = Field(ge=0)
    plan_staff: int = Field(ge=0)
    baseline_service_pm: float = Field(ge=0)
    plan_service_pm: float = Field(ge=0)
    baseline_growth_pm: float
    plan_growth_pm: float
    baseline_wait_s: float | None = None
    plan_wait_s: float | None = None
    baseline_clear_s: float | None = None
    plan_clear_s: float | None = None
    capped_by_capacity: bool = False


class PlanResultOut(BaseModel):
    label: str
    provenance: str = "SIMULATED"
    baseline_split: tuple[float, float]
    plan_split: tuple[float, float]
    route_loads: tuple[RouteLoadOut, ...]
    baseline_attention: tuple[str, ...] = ()
    plan_attention: tuple[str, ...] = ()
    newly_flagged: tuple[str, ...]
    relieved: tuple[str, ...]
    suggested_staff: tuple[StaffSuggestionOut, ...]
    queue_changes: tuple[QueueChangeOut, ...] = ()
    assumptions: dict[str, str] = Field(default_factory=dict)


class StaffingEffectOut(BaseModel):
    """Effect preview for one staff count: review value, never an instruction."""

    staff: int = Field(ge=0)
    arrival_per_min: float = Field(ge=0)
    service_per_min: float = Field(ge=0)
    capacity_per_min: float = Field(ge=0)
    growth_per_min: float
    wait_s: float | None
    clear_s: float | None
    capped_by_capacity: bool
