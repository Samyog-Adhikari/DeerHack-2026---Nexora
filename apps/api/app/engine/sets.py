import math
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence

from app.config import DEFAULT_THRESHOLDS, Thresholds

Point = tuple[float, float]
Grid = dict[tuple[int, int], list[int]]


def _cell(value: float, radius: float) -> int:
    """Bucket index, nudged so a tiny negative float does not fall a cell back.

    Without the nudge a coordinate of -1e-47 lands in bucket -1 while a real
    neighbour at exactly one radius lives in bucket 1, and the 3x3 search misses
    it. The nudge is far smaller than any meaningful distance and does not move
    a point across a real boundary.
    """
    return math.floor(value / radius + 1e-9)


def _build_grid(points: Sequence[Point], radius: float) -> Grid:
    grid: Grid = {}
    for position, (x, y) in enumerate(points):
        key = (_cell(x, radius), _cell(y, radius))
        grid.setdefault(key, []).append(position)
    return grid


def _neighbours(points: Sequence[Point], grid: Grid, radius: float, index: int) -> tuple[int, ...]:
    if radius <= 0:
        return (index,)
    target = points[index]
    cell = (_cell(target[0], radius), _cell(target[1], radius))
    found: list[int] = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            found.extend(grid.get((cell[0] + dx, cell[1] + dy), ()))
    return tuple(sorted(o for o in found if math.dist(target, points[o]) <= radius))


def neighbourhood(points: Sequence[Point], index: int, radius: float) -> tuple[int, ...]:
    """Neighbours of one point within `radius`, using a spatial hash grid."""
    return _neighbours(points, _build_grid(points, radius) if radius > 0 else {}, radius, index)


def neighbours_all(points: Sequence[Point], radius: float) -> tuple[tuple[int, ...], ...]:
    """Neighbour lists for every point, in index order."""
    grid = _build_grid(points, radius) if radius > 0 else {}
    return tuple(_neighbours(points, grid, radius, i) for i in range(len(points)))


def attention_set(indicators_by_zone: Mapping[str, Sequence[str]]) -> frozenset[str]:
    """Zones with at least two indicators above their thresholds."""
    return frozenset(zone for zone, fired in indicators_by_zone.items() if len(fired) >= 2)


def unmeasured_set(
    age_by_zone: Mapping[str, float],
    faulted_zones: Iterable[str],
    thresholds: Thresholds = DEFAULT_THRESHOLDS,
    all_zones: Iterable[str] | None = None,
) -> frozenset[str]:
    """No data, data older than the stale limit, or a sensor fault.

    When `all_zones` is given, a zone with no age entry at all counts as having
    no data and therefore joins U. U is never part of the "not flagged" claim.
    """
    faults = frozenset(faulted_zones)
    stale = {zone for zone, age in age_by_zone.items() if age > thresholds.stale_limit_s or age < 0}
    missing = frozenset(all_zones) - set(age_by_zone) if all_zones is not None else frozenset()
    return frozenset(stale | faults | missing)


def complement(
    all_zones: Iterable[str],
    attention: Iterable[str],
    unmeasured: Iterable[str],
) -> frozenset[str]:
    """Everything else: labelled "not flagged", never called safe."""
    return frozenset(all_zones) - frozenset(attention) - frozenset(unmeasured)


def partition(
    items: Iterable[Hashable], predicate: Callable[[Hashable], bool]
) -> tuple[frozenset[Hashable], frozenset[Hashable]]:
    """Split a set in two: the parts are disjoint and their union is the whole."""
    inside: set[Hashable] = set()
    outside: set[Hashable] = set()
    for item in items:
        (inside if predicate(item) else outside).add(item)
    return frozenset(inside), frozenset(outside)


def is_partition(all_zones: Iterable[str], parts: Sequence[Iterable[str]]) -> bool:
    """True when parts are pairwise disjoint and together cover every zone."""
    whole = frozenset(all_zones)
    seen: set[str] = set()
    for part in parts:
        current = frozenset(part)
        if seen & current:
            return False
        seen |= current
    return seen == whole


def plan_difference(
    baseline: Iterable[str], plan: Iterable[str]
) -> tuple[frozenset[str], frozenset[str]]:
    """(newly flagged, relieved) between a baseline decision and a plan decision."""
    base = frozenset(baseline)
    planned = frozenset(plan)
    return planned - base, base - planned
