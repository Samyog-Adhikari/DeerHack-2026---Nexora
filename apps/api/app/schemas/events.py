from typing import Literal

from pydantic import BaseModel

EventKind = Literal[
    "flag_raised",
    "flag_cleared",
    "source_fault",
    "source_recovered",
    "integrity_violation",
    "capacity_changed",
    "scenario_started",
]


class EngineEventOut(BaseModel):
    """One transition record returned by the engine (no I/O side effects)."""

    t: float
    kind: EventKind
    zone_id: str | None = None
    message: str
    details: dict[str, object] = {}
