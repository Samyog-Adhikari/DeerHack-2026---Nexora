import pytest

from app.engine import staffing


def test_needed_is_the_ceiling_of_arrivals_over_rate() -> None:
    assert staffing.needed_staff(20, 4) == 5
    assert staffing.needed_staff(13, 4) == 4
    assert staffing.needed_staff(0, 4) == 0
    assert staffing.needed_staff(20, 0) == 0


def test_three_staff_leave_the_queue_growing_by_eight_per_minute() -> None:
    effect = staffing.preview(20, 3, 4, 24, 0)
    assert effect.service_per_min == pytest.approx(12)
    assert effect.growth_per_min == pytest.approx(8)
    assert effect.clear_s is None
    assert not effect.capped_by_capacity


def test_five_staff_match_the_arrival_rate() -> None:
    effect = staffing.preview(20, 5, 4, 40, 0)
    assert effect.service_per_min == pytest.approx(20)
    assert effect.growth_per_min == pytest.approx(0)


def test_six_staff_drain_the_queue() -> None:
    effect = staffing.preview(20, 6, 4, 40, 8)
    assert effect.service_per_min == pytest.approx(24)
    assert effect.growth_per_min == pytest.approx(-4)
    assert effect.clear_s == pytest.approx(8 / ((24 - 20) / 60))


def test_staff_beyond_capacity_add_no_further_gain() -> None:
    six = staffing.preview(20, 6, 4, 24, 0)
    eight = staffing.preview(20, 8, 4, 24, 0)
    assert six.service_per_min == pytest.approx(24)
    assert eight.service_per_min == pytest.approx(24)
    assert eight.capped_by_capacity
