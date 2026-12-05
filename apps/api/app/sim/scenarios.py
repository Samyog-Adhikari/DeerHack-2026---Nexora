"""Scenario inputs for the demo runtime.

Everything here is SIMULATED. The numbers are ASSUMPTIONs chosen to make the
engine produce a visible queue or a slow exit; they are not measurements.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Scenario:
    id: str
    label: str
    description: str
    entry_per_min: Callable[[float], float]
    capacity: tuple[tuple[str, float], ...] = field(default=())


def _constant(rate: float) -> Callable[[float], float]:
    return lambda _t: rate


def _surge(_t: float) -> float:
    return 12.0 if _t < 15.0 else 60.0


SCENARIOS: dict[str, Scenario] = {
    "S1": Scenario(
        id="S1",
        label="Balanced venue",
        description="ASSUMPTION — steady 12 people/min through door 1",
        entry_per_min=_constant(12.0),
    ),
    "S2": Scenario(
        id="S2",
        label="Entry surge",
        description="ASSUMPTION — 12 people/min, then 60 after 15 s",
        entry_per_min=_surge,
    ),
    "S3": Scenario(
        id="S3",
        label="Slow exit",
        description="ASSUMPTION — 18 people/min in, both exits narrowed to 0.2 people/s",
        entry_per_min=_constant(18.0),
        capacity=(("exitA", 0.2), ("exitB", 0.2)),
    ),
    "S5": Scenario(
        id="S5",
        label="Registration queue",
        description="ASSUMPTION — 20 people/min arriving at a 12 people/min desk",
        entry_per_min=_constant(20.0),
    ),
}

SCENARIO_IDS: tuple[str, ...] = tuple(SCENARIOS)
