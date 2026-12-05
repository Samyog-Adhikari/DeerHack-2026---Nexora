from hypothesis import given, settings
from hypothesis import strategies as st

from app.engine.conservation import check
from app.engine.state import VenueState
from app.schemas.venue import Venue


def test_check_holds_for_a_balanced_venue() -> None:
    result = check(0, 12, 20, 8)
    assert result.ok
    assert result.delta == 0


def test_check_reports_a_violation_with_its_delta() -> None:
    result = check(10, 14, 5, 0)
    assert not result.ok
    assert result.delta == -1


@settings(max_examples=50)
@given(
    st.lists(
        st.tuples(
            st.sampled_from(["door1", "door2", "exitA", "exitB"]),
            st.integers(1, 3),
        ),
        max_size=40,
    )
)
def test_total_always_equals_entered_minus_exited(
    demo_venue: Venue, sequence: list[tuple[str, int]]
) -> None:
    state = VenueState.from_venue(demo_venue)
    for conn_id, count in sequence:
        conn = demo_venue.connection(conn_id)
        if demo_venue.zone(conn.from_zone).kind != "source":
            # Only people already in the origin zone can make this crossing.
            count = min(count, state.zones[conn.from_zone].occupancy)
            if count == 0:
                continue
        state.record_crossing(conn_id, count)
        total = state.total_occupancy()
        assert check(0, total, state.entered, state.exited).ok, conn_id


def test_internal_crossings_leave_the_total_unchanged(state: VenueState) -> None:
    state.record_crossing("door1", 4)
    before = state.total_occupancy()
    state.record_crossing("door2", 3)
    assert state.total_occupancy() == before


def test_an_exit_crossing_removes_people_from_the_total(state: VenueState) -> None:
    state.record_crossing("door1", 5)
    state.record_crossing("door2", 5)
    state.record_exit_crossing("exitA", 2)
    assert state.total_occupancy() == 3
    assert state.exited == 2
    assert check(0, state.total_occupancy(), state.entered, state.exited).ok
