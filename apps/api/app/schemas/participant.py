from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ParticipantIn(BaseModel):
    """Consent and zone only. Latitude and longitude are not fields at all."""

    model_config = ConfigDict(extra="forbid")

    venue_id: str = Field(min_length=1)
    event_id: str = Field(min_length=1)
    consent: bool
    zone_id: str | None = None
    accuracy_m: float | None = Field(default=None, ge=0, le=10_000)
    mode: Literal["gps", "manual"] = "manual"


class HeartbeatIn(BaseModel):
    """Heartbeat carries only the zone, accuracy and mode."""

    model_config = ConfigDict(extra="forbid")

    zone_id: str = Field(min_length=1)
    accuracy_m: float | None = Field(default=None, ge=0, le=10_000)
    mode: Literal["gps", "manual"] = "manual"
