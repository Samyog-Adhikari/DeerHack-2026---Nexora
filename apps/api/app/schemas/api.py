from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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
