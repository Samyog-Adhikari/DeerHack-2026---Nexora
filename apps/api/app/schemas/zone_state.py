from typing import Literal

from pydantic import BaseModel, Field

Provenance = Literal["MEASURED", "ESTIMATED", "SIMULATED", "ASSUMPTION"]
Quality = Literal["valid", "suspect", "stale"]


class ZoneStateOut(BaseModel):
    zone_id: str
    name: str
    occupancy: int = Field(ge=0)
    density: float = Field(ge=0)
    reference_density: float = Field(gt=0)
    arrivals_30s: int = Field(ge=0)
    departures_30s: int = Field(ge=0)
    queue: int = Field(ge=0)
    wait_s: float | None
    clear_s: float | None
    indicators: tuple[str, ...] = ()
    in_attention: bool = False
    in_unmeasured: bool = False
    provenance: Provenance
    age_s: float = Field(ge=0)
    quality: Quality


class QueuePointOut(BaseModel):
    conn_id: str
    name: str
    zone_id: str
    arrival_per_min: float = Field(ge=0)
    service_per_min: float = Field(ge=0)
    capacity_per_min: float = Field(ge=0)
    growth_per_min: float
    queue: float = Field(ge=0)
    wait_s: float | None
    clear_s: float | None
    staff: int = Field(ge=0)
    per_staff_rate_pm: float = Field(ge=0)
    needed_staff: int = Field(default=0, ge=0)
    rising: bool
    waiting_occupancy: int = Field(ge=0)
    provenance: Provenance


class DoorCountOut(BaseModel):
    conn_id: str
    name: str
    direction: Literal["in", "out"]
    in_total: int = Field(ge=0)
    out_total: int = Field(ge=0)
    in_30s: int = Field(ge=0)
    out_30s: int = Field(ge=0)
    provenance: Provenance
    age_s: float = Field(ge=0)


class SourceStatusOut(BaseModel):
    id: str
    label: str
    provenance: Provenance
    link: Literal["ok", "fault"]
    age_s: float = Field(ge=0)


class IntegrityOut(BaseModel):
    ok: bool
    delta: float
    entered: int = Field(ge=0)
    exited: int = Field(ge=0)


class TickOut(BaseModel):
    t: float = Field(ge=0)
    venue_total: int = Field(ge=0)
    zones: tuple[ZoneStateOut, ...]
    set_a: tuple[str, ...]
    set_u: tuple[str, ...]
    queue: tuple[QueuePointOut, ...]
    doors: tuple[DoorCountOut, ...]
    sources: tuple[SourceStatusOut, ...]
    integrity: IntegrityOut
