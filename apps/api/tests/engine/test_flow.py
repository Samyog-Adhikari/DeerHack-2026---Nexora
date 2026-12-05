from collections import deque

import pytest

from app.engine import flow


def test_density_is_people_per_square_metre() -> None:
    assert flow.density(45, 160) == pytest.approx(0.28125)
    assert flow.density(10, 0) == 0.0


def test_speed_falls_as_density_rises() -> None:
    free = flow.speed(0.0, 4.0, 1.3, 0.25)
    half = flow.speed(2.0, 4.0, 1.3, 0.25)
    jam = flow.speed(4.0, 4.0, 1.3, 0.25)
    assert free == pytest.approx(1.3)
    assert half == pytest.approx(0.65)
    assert jam == pytest.approx(0.25)


def test_speed_never_drops_below_the_floor() -> None:
    assert flow.speed(10.0, 4.0, 1.3, 0.25) == pytest.approx(0.25)


def test_window_count_only_counts_the_trailing_window() -> None:
    events = [(0.0, 1), (5.0, 2), (25.0, 3), (40.0, 4)]
    assert flow.window_count(events, 30.0, 30.0) == 6
    assert flow.window_count(events, 45.0, 30.0) == 7


def test_window_series_is_oldest_first() -> None:
    events = [(1.0, 1), (12.0, 2), (22.0, 3), (32.0, 4)]
    series = flow.window_sum_series(events, 40.0, 10.0, 3)
    assert series == (2, 3, 4)
    assert flow.rising(series)


def test_rising_needs_every_window_to_grow() -> None:
    assert not flow.rising((2, 5, 5))
    assert not flow.rising((1,))
    assert flow.rising((1, 2, 3))


def test_prune_drops_old_crossings() -> None:
    events: deque[tuple[float, int]] = deque([(0.0, 1), (20.0, 2)])
    flow.prune(events, 40.0, 30.0)
    assert list(events) == [(20.0, 2)]
