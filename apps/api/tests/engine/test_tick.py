import pytest

from app.engine.state import VenueState
from app.engine.tick import aggregate
from app.schemas.venue import Venue


def test_aggregate_labels_every_zone_and_balances(demo_venue: Venue, state: VenueState) -> None:
    for _ in range(5):
        state.record_crossing("door1")

    result = aggregate(state)

    assert result.venue_total == 5
    assert result.integrity.ok
    assert result.integrity.delta == 0
    assert result.integrity.entered == 5
    assert result.integrity.exited == 0

    for zone in result.zones:
        assert zone.provenance in {"MEASURED", "ESTIMATED", "SIMULATED"}
        assert zone.quality in {"valid", "suspect", "stale"}
        assert zone.age_s >= 0


def test_door_counts_keep_their_direction(demo_venue: Venue) -> None:
    state = VenueState.from_venue(demo_venue)
    for _ in range(5):
        state.record_crossing("door1")
    state.record_crossing("door2", 5)
    state.record_exit_crossing("exitA", 2)

    result = aggregate(state)
    doors = {door.conn_id: door for door in result.doors}

    assert doors["door1"].direction == "in"
    assert doors["door1"].in_total == 5
    assert doors["exitA"].direction == "out"
    assert doors["exitA"].out_total == 2


def test_queue_panel_matches_the_hand_example(demo_venue: Venue) -> None:
    # Hand-worked case: 10 crossings in 30 s = 20 people/min at registration,
    # 3 staff x 4 people/min = 12 served, so growth is +8/min.
    state = VenueState.from_venue(demo_venue)
    for _ in range(10):
        state.record_crossing("door2")

    result = aggregate(state, now=0, dt=60)
    point = next(item for item in result.queue if item.conn_id == "door2")

    assert point.arrival_per_min == pytest.approx(20)
    assert point.service_per_min == pytest.approx(12)
    assert point.growth_per_min == pytest.approx(8)
    assert point.queue == pytest.approx(8)
    assert point.wait_s == pytest.approx(40)
    assert point.clear_s is None
    assert point.waiting_occupancy == 0


def test_a_silent_hardware_zone_turns_unmeasured(demo_venue: Venue) -> None:
    state = VenueState.from_venue(demo_venue)
    state.set_zone_source("ENT", "hardware:node-door-1")
    aggregate(state, now=0)

    result = aggregate(state, now=6)
    entrance = next(zone for zone in result.zones if zone.zone_id == "ENT")

    assert entrance.in_unmeasured
    assert entrance.provenance == "MEASURED"
    assert entrance.quality == "stale"
    assert "ENT" in result.set_u
    assert "ENT" not in result.set_a
    assert any(source.id == "hardware:node-door-1" for source in result.sources)


def test_fault_and_capacity_changes_are_event_records(demo_venue: Venue) -> None:
    state = VenueState.from_venue(demo_venue)
    state.mark_fault("door1", True)
    state.mark_fault("door1", False)
    state.set_capacity("exitB", 0.5)
    state.start_scenario("S2")

    kinds = [event.kind for event in state.drain_events()]
    assert kinds == [
        "source_fault",
        "source_recovered",
        "capacity_changed",
        "scenario_started",
    ]
    assert state.drain_events() == ()


def test_attention_events_come_from_the_engine(demo_venue: Venue) -> None:
    # The hall fires I3 (arrivals with no departures) and I4 (queue over 10).
    state = VenueState.from_venue(demo_venue)
    for _ in range(10):
        state.record_crossing("door2")

    first = aggregate(state, now=0, dt=120)
    assert "HALL" in first.set_a
    raised = [event for event in state.drain_events() if event.kind == "flag_raised"]
    assert raised and raised[0].zone_id == "HALL"

    aggregate(state, now=90, dt=120)
    aggregate(state, now=111)
    cleared = [event for event in state.drain_events() if event.kind == "flag_cleared"]
    assert cleared and cleared[0].zone_id == "HALL"


def test_integrity_violation_is_reported_when_counts_disagree(demo_venue: Venue) -> None:
    state = VenueState.from_venue(demo_venue)
    state.record_crossing("door1", 3)
    state.zones["ENT"].occupancy += 4  # a deliberate bookkeeping error

    result = aggregate(state)
    assert not result.integrity.ok
    assert result.integrity.delta == pytest.approx(4)
    assert any(event.kind == "integrity_violation" for event in state.drain_events())


def test_clone_keeps_the_run_independent(demo_venue: Venue) -> None:
    state = VenueState.from_venue(demo_venue)
    state.record_crossing("door1", 2)
    clone = state.clone()
    clone.record_crossing("door1", 5)
    assert state.zones["ENT"].occupancy == 2
    assert clone.zones["ENT"].occupancy == 7
