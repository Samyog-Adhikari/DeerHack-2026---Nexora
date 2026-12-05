import math
from dataclasses import dataclass

from app.engine.queue import time_to_clear, wait_time

DEFAULT_STAFF = 3  # ASSUMPTION — demo starting point, adjustable in the planner


def needed_staff(arrival_per_min: float, per_staff_rate_pm: float) -> int:
    """needed = ceil(arrival rate / per-staff service rate)."""
    if per_staff_rate_pm <= 0:
        return 0
    return math.ceil(max(0.0, arrival_per_min) / per_staff_rate_pm)


@dataclass(frozen=True)
class StaffingEffect:
    """Review value for one staff count: growth, wait and time to clear."""

    staff: int
    arrival_per_min: float
    service_per_min: float
    capacity_per_min: float
    growth_per_min: float
    wait_s: float | None
    clear_s: float | None
    capped_by_capacity: bool


def preview(
    arrival_per_min: float,
    staff: int,
    per_staff_rate_pm: float,
    capacity_per_min: float,
    queue: float,
) -> StaffingEffect:
    capacity = max(0.0, capacity_per_min)
    raw = max(0, staff) * per_staff_rate_pm
    service = min(capacity, raw)
    return StaffingEffect(
        staff=max(0, staff),
        arrival_per_min=arrival_per_min,
        service_per_min=service,
        capacity_per_min=capacity,
        growth_per_min=arrival_per_min - service,
        wait_s=wait_time(queue, service),
        clear_s=time_to_clear(queue, arrival_per_min, service),
        capped_by_capacity=raw > capacity,
    )
