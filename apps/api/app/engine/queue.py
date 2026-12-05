from dataclasses import dataclass


def service_rate_per_min(staff: int, per_staff_rate_pm: float, capacity_per_min: float) -> float:
    """Service is capped by the connection capacity, never only by staff."""
    return min(capacity_per_min, max(0, staff) * per_staff_rate_pm)


def step(queue: float, arrival_per_min: float, service_per_min: float, dt: float) -> float:
    """Queue cannot go below zero: a surplus of service simply leaves it empty."""
    value = queue + (arrival_per_min - service_per_min) / 60.0 * dt
    return max(0.0, value)


def wait_time(queue: float, service_per_min: float) -> float | None:
    """Estimated wait in seconds, undefined when nobody is being served."""
    if service_per_min <= 0:
        return None
    return queue / service_per_min * 60.0


def time_to_clear(queue: float, arrival_per_min: float, service_per_min: float) -> float | None:
    """Seconds until the queue empties, undefined unless service exceeds arrivals."""
    if service_per_min <= arrival_per_min:
        return None
    return queue / ((service_per_min - arrival_per_min) / 60.0)


@dataclass(frozen=True)
class QueueModel:
    queue: float
    arrival_per_min: float
    service_per_min: float
    capacity_per_min: float
    growth_per_min: float
    wait_s: float | None
    clear_s: float | None


def model(
    queue: float,
    arrival_per_min: float,
    staff: int,
    per_staff_rate_pm: float,
    capacity_per_min: float,
) -> QueueModel:
    capacity = max(0.0, capacity_per_min)
    service = service_rate_per_min(staff, per_staff_rate_pm, capacity)
    return QueueModel(
        queue=queue,
        arrival_per_min=arrival_per_min,
        service_per_min=service,
        capacity_per_min=capacity,
        growth_per_min=arrival_per_min - service,
        wait_s=wait_time(queue, service),
        clear_s=time_to_clear(queue, arrival_per_min, service),
    )
