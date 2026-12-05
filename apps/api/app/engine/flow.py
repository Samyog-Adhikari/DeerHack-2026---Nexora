from collections import deque
from collections.abc import Sequence

FlowEvent = tuple[float, int]


def density(occupancy: int, area_m2: float) -> float:
    """People per square metre for one zone."""
    if area_m2 <= 0:
        return 0.0
    return occupancy / area_m2


def speed(density: float, jam_density: float, free_speed: float, min_speed: float) -> float:
    """Greenshields-type slowdown: speed falls as density approaches jam density."""
    if jam_density <= 0:
        return free_speed
    value = free_speed * (1.0 - density / jam_density)
    return max(min_speed, value)


def rate_per_min(count: float, window_s: float) -> float:
    """Counts in a window converted to a per-minute rate."""
    if window_s <= 0:
        return 0.0
    return count / window_s * 60.0


def window_count(events: Sequence[FlowEvent], now: float, window_s: float) -> int:
    """Count of crossings inside the trailing window, never future events."""
    return sum(value for t, value in events if 0.0 <= now - t <= window_s)


def window_sum_series(
    events: Sequence[FlowEvent], now: float, window_s: float, windows: int
) -> tuple[int, ...]:
    """Crossing counts for the last `windows` consecutive windows, oldest first."""
    series: list[int] = []
    for index in range(windows, 0, -1):
        start = now - index * window_s
        end = start + window_s
        series.append(sum(value for t, value in events if start < t <= end))
    return tuple(series)


def rising(series: Sequence[int]) -> bool:
    """True when every window holds more crossings than the one before."""
    if len(series) < 2:
        return False
    return all(series[i + 1] > series[i] for i in range(len(series) - 1))


def prune(events: deque[FlowEvent], now: float, window_s: float) -> None:
    """Drop crossings that fell out of the trailing window."""
    while events and now - events[0][0] > window_s:
        events.popleft()
