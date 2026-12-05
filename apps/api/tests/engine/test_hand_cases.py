"""Hand-worked formulas from the science foundation, plus set-theory rules."""

import pytest

from app.config import Thresholds
from app.engine import flow, queue, sets, staffing
from app.engine.attention import AttentionState, update
from app.schemas.venue import Venue

# ---------------------------------------------------------------- the hand case


def test_hand_worked_registration_case() -> None:
    arrivals_pm = 20.0
    staff = 3
    per_staff_pm = 4.0
    capacity_pm = 0.8 * 60  # door2 is the registration service point: 48/min

    model = queue.model(0.0, arrivals_pm, staff, per_staff_pm, capacity_pm)

    assert model.service_per_min == pytest.approx(12)
    assert model.growth_per_min == pytest.approx(8)

    needed = staffing.needed_staff(arrivals_pm, per_staff_pm)
    assert needed == 5
    assert needed - staff == 2

    proposal = staffing.preview(arrivals_pm, needed, per_staff_pm, capacity_pm, queue=0.0)
    assert proposal.service_per_min == pytest.approx(20)
    assert proposal.growth_per_min == pytest.approx(0)
    assert proposal.capped_by_capacity is False


def test_queue_step_never_goes_negative() -> None:
    assert queue.step(0.0, 20, 12, 60) == pytest.approx(8)
    assert queue.step(0.0, 5, 12, 60) == pytest.approx(0)


def test_wait_is_undefined_without_service() -> None:
    assert queue.wait_time(8, 12) == pytest.approx(40)
    assert queue.wait_time(8, 0) is None


def test_clear_time_needs_service_above_arrivals() -> None:
    assert queue.time_to_clear(8, 20, 12) is None
    assert queue.time_to_clear(8, 20, 20) is None
    assert queue.time_to_clear(8, 20, 30) == pytest.approx(48)


def test_service_is_capped_by_connection_throughput() -> None:
    capped = staffing.preview(20, 10, 4, capacity_per_min=24, queue=0.0)
    assert capped.service_per_min == pytest.approx(24)
    assert capped.capped_by_capacity is True
    assert capped.growth_per_min == pytest.approx(-4)

    uncapped = staffing.preview(20, 10, 4, capacity_per_min=48, queue=0.0)
    assert uncapped.service_per_min == pytest.approx(40)
    assert uncapped.capped_by_capacity is False


def test_density_and_rate_use_usable_area_and_time() -> None:
    assert flow.density(40, 160) == pytest.approx(0.25)
    assert flow.density(40, 0) == 0.0
    assert flow.rate_per_min(10, 30) == pytest.approx(20)
    assert flow.rate_per_min(10, 0) == 0.0


# ------------------------------------------------------------- attention rules


def test_attention_joins_at_two_indicators() -> None:
    joined = update(AttentionState(), ("I3", "I4"), now=0)
    assert joined.in_a is True
    assert update(AttentionState(), ("I3",), now=0).in_a is False


def test_attention_needs_twenty_clear_seconds() -> None:
    state = update(AttentionState(), ("I3", "I4"), now=0)

    state = update(state, (), now=10)  # clock starts at 10
    assert state.in_a is True and state.clear_since == 10

    state = update(state, (), now=29.9)  # 19.9 s clear
    assert state.in_a is True

    state = update(state, ("I4",), now=30)  # an indicator restarts the clock
    assert state.in_a is True
    assert state.clear_since is None

    state = update(state, (), now=40)
    state = update(state, (), now=60)  # 20 s after the restart
    assert state.in_a is False
    assert state.clear_since is None


# ------------------------------------------------------------- unmeasured set


def test_unmeasured_set_uses_the_stale_limit_and_faults() -> None:
    thresholds = Thresholds()
    fresh = {"ENT": 5.0, "HALL": 0.2}
    assert sets.unmeasured_set(fresh, [], thresholds) == frozenset()

    stale = {"ENT": 5.01, "HALL": 0.2}
    assert sets.unmeasured_set(stale, [], thresholds) == frozenset({"ENT"})
    assert sets.unmeasured_set(fresh, ["HALL"], thresholds) == frozenset({"HALL"})

    missing = {"HALL": 0.2}
    assert sets.unmeasured_set(missing, [], thresholds, all_zones=["ENT", "HALL"]) == frozenset(
        {"ENT"}
    )


def test_unmeasured_zones_never_come_back_as_not_flagged() -> None:
    all_zones = ["ENT", "HALL", "EXIT_A"]
    attention = {"HALL"}
    unmeasured = {"ENT"}

    rest = sets.complement(all_zones, attention, unmeasured)

    assert rest == frozenset({"EXIT_A"})
    assert not rest & attention
    assert not rest & unmeasured


# -------------------------------------------------------------- set arithmetic


def test_partition_is_disjoint_and_complete() -> None:
    zones = ["OUT", "ENT", "HALL", "EXIT_A", "EXIT_B"]
    flagged = {"HALL"}
    inside, outside = sets.partition(zones, lambda zone: zone in flagged)

    assert inside.isdisjoint(outside)
    assert inside | outside == frozenset(zones)
    assert sets.is_partition(zones, [inside, outside]) is True


def test_partition_check_rejects_overlap_and_gaps() -> None:
    assert sets.is_partition(["A", "B", "C"], [{"A", "B"}, {"B", "C"}]) is False
    assert sets.is_partition(["A", "B", "C"], [{"A"}, {"B"}]) is False
    assert sets.is_partition(["A", "B"], [{"A"}, {"B"}, set()]) is True


def test_plan_difference_names_newly_flagged_and_relieved() -> None:
    newly, relieved = sets.plan_difference(["ENT", "HALL"], ["HALL", "EXIT_B"])

    assert newly == frozenset({"EXIT_B"})
    assert relieved == frozenset({"ENT"})


# -------------------------------------------------------- the venue as written


def test_demo_venue_matches_the_documented_zone_and_door_set(demo_venue: Venue) -> None:
    assert [zone.zone_id for zone in demo_venue.zones] == ["OUT", "ENT", "HALL", "EXIT_A", "EXIT_B"]
    assert [conn.conn_id for conn in demo_venue.connections] == [
        "door1",
        "door2",
        "exitA",
        "exitB",
    ]

    capacities = {conn.conn_id: conn.capacity_pps for conn in demo_venue.connections}
    assert capacities == {"door1": 1.2, "door2": 0.8, "exitA": 1.5, "exitB": 1.5}

    service = demo_venue.service_points()
    assert [conn.conn_id for conn in service] == ["door2"]
    assert service[0].per_staff_rate_pm == 4
