import pytest

from app.engine import plan_eval
from tests.helpers import make_venue


def test_plan_flags_a_route_the_baseline_left_alone() -> None:
    venue = make_venue(exit_capacity_pps=1.0)  # 60 people per minute
    result = plan_eval.project(venue, 90, (0.9, 0.1))
    loads = {route.conn_id: route for route in result.route_loads}

    assert loads["exit_a"].baseline_util == pytest.approx(0.75)
    assert loads["exit_a"].plan_util == pytest.approx(1.35)
    assert result.newly_flagged == ("EXIT_A",)
    assert result.relieved == ()
    assert result.label == plan_eval.PLAN_LABEL


def test_plan_relieves_the_quiet_exit() -> None:
    venue = make_venue(exit_capacity_pps=0.5)  # 30 people per minute
    result = plan_eval.project(venue, 70, (0.9, 0.1))
    assert result.newly_flagged == ()
    assert result.relieved == ("EXIT_B",)


def test_plan_split_is_kept_on_the_result() -> None:
    venue = make_venue()
    result = plan_eval.project(venue, 60, (0.7, 0.3))
    assert result.plan_split == pytest.approx((0.7, 0.3))
    assert result.baseline_split == pytest.approx((0.5, 0.5))


def test_suggested_staff_uses_the_ceil_rule() -> None:
    venue = make_venue()
    result = plan_eval.project(venue, 60, (0.5, 0.5), service_arrivals={"registration": 20})
    suggestion = result.suggested_staff[0]
    assert suggestion.arrival_per_min == pytest.approx(20)
    assert suggestion.needed == 5
    assert suggestion.current == 3
