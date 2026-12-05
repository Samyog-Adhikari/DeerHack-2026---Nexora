from pydantic import BaseModel, ConfigDict, Field


class ReadingIn(BaseModel):
    """Doorway packet from a counter node.

    Extra fields are forbidden: the server stamps its own time and never trusts
    the device clock.
    """

    model_config = ConfigDict(extra="forbid")

    device_id: str = Field(min_length=1, max_length=64)
    sequence_id: int = Field(ge=0)
    door_id: str = Field(min_length=1, max_length=64)
    count_in: int = Field(ge=0, le=50)
    count_out: int = Field(ge=0, le=50)
    interval_ms: int = Field(ge=100, le=60_000)
    sensor_ok: bool = True
    uptime_s: int = Field(ge=0)


class ReadingAccepted(BaseModel):
    quality: str
    received_at: float
    provenance: str = "MEASURED"
