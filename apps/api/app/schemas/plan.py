from pydantic import BaseModel, Field


class RouteLoadOut(BaseModel):
    conn_id: str
    name: str
    baseline_load_pm: float = Field(ge=0)
    plan_load_pm: float = Field(ge=0)
    capacity_pm: float = Field(ge=0)
    baseline_util: float = Field(ge=0)
    plan_util: float = Field(ge=0)


class StaffSuggestionOut(BaseModel):
    conn_id: str
    name: str
    arrival_per_min: float = Field(ge=0)
    per_staff_rate_pm: float = Field(gt=0)
    current: int = Field(ge=0)
    needed: int = Field(ge=0)


class PlanResultOut(BaseModel):
    label: str
    baseline_split: tuple[float, float]
    plan_split: tuple[float, float]
    route_loads: tuple[RouteLoadOut, ...]
    newly_flagged: tuple[str, ...]
    relieved: tuple[str, ...]
    suggested_staff: tuple[StaffSuggestionOut, ...]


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
