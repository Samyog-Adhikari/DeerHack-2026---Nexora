import pytest

from app.engine import queue


def test_twenty_arrivals_against_twelve_served_grows_eight_per_minute() -> None:
    model = queue.model(0.0, 20, 3, 4, 24)
    assert model.growth_per_min == pytest.approx(8)
    assert model.service_per_min == pytest.approx(12)

    after_minute = queue.step(0.0, 20, model.service_per_min, 60)
    assert after_minute == pytest.approx(8)

    backlog = queue.model(after_minute, 20, 3, 4, 24)
    assert backlog.wait_s == pytest.approx(40)
    assert backlog.clear_s is None


def test_time_to_clear_when_service_exceeds_arrivals() -> None:
    clear = queue.time_to_clear(6, 10, 12)
    assert clear == pytest.approx(180)


def test_queue_drains_but_never_goes_negative() -> None:
    assert queue.step(2.0, 0, 12, 60) == 0.0
    assert queue.step(1.0, 0, 12, 10) == pytest.approx(0.0)


def test_service_is_capped_by_the_connection_capacity() -> None:
    assert queue.service_rate_per_min(6, 4, 24) == pytest.approx(24)
    assert queue.service_rate_per_min(3, 4, 24) == pytest.approx(12)
    assert queue.service_rate_per_min(0, 4, 24) == pytest.approx(0)


def test_wait_is_undefined_without_service() -> None:
    assert queue.wait_time(5, 0) is None
