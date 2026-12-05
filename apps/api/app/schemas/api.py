from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ScenarioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario: Literal["S1", "S2", "S3", "S5"]


class ControlIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["start", "pause", "reset", "speed"]
    speed: float | None = Field(default=None, ge=0.5, le=10.0)


class CapacityIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conn_id: str = Field(min_length=1, max_length=64)
    capacity_pps: float = Field(ge=0.0, le=5.0)


class StaffIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conn_id: str = Field(min_length=1, max_length=64)
    staff: int = Field(ge=0, le=50)


class ApproveIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=200)


class PlanEvaluateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    split: tuple[float, float] = (0.6, 0.4)
    staff: dict[str, int] | None = None
    registration_staff: int | None = Field(default=None, ge=0, le=50)
    inflow_per_min: float | None = Field(default=None, ge=0.0, le=1000.0)
    service_arrivals: dict[str, float] | None = None

    @field_validator("split")
    @classmethod
    def _valid_split(cls, value: tuple[float, float]) -> tuple[float, float]:
        if value[0] < 0 or value[1] < 0 or (value[0] + value[1]) <= 0:
            raise ValueError("split shares must be non-negative and sum to more than 0")
        return value

    @field_validator("staff")
    @classmethod
    def _valid_staff(cls, value: dict[str, int] | None) -> dict[str, int] | None:
        if value is None:
            return None
        for conn_id, count in value.items():
            if count < 0 or count > 50:
                raise ValueError(f"staff for {conn_id!r} must be between 0 and 50")
        return value


class PlanApproveIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(
        default="Plan approved for human review; no action was sent.",
        min_length=1,
        max_length=200,
    )
    split: tuple[float, float] | None = None
    staff: dict[str, int] | None = None
    registration_staff: int | None = Field(default=None, ge=0, le=50)
