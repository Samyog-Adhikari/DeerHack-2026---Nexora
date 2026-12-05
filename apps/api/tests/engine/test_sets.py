import math

from hypothesis import given, settings
from hypothesis import strategies as st

from app.config import DEFAULT_THRESHOLDS
from app.engine import sets


@settings(max_examples=50)
@given(st.sets(st.integers(min_value=0, max_value=30)), st.integers(min_value=0, max_value=15))
def test_partition_is_disjoint_and_its_union_is_the_whole(items: set[int], pivot: int) -> None:
    inside, outside = sets.partition(items, lambda item: item <= pivot)
    assert inside & outside == frozenset()
    assert inside | outside == frozenset(items)


def test_complement_excludes_attention_and_unmeasured_zones() -> None:
    zones = {"A", "B", "C", "D"}
    not_flagged = sets.complement(zones, {"A"}, {"C"})
    assert not_flagged == frozenset({"B", "D"})


def test_unmeasured_includes_stale_and_faulted_zones() -> None:
    result = sets.unmeasured_set({"A": 0.5, "B": 9.0}, {"C"})
    assert result == frozenset({"B", "C"})


def test_a_zone_without_data_is_never_treated_as_not_flagged() -> None:
    all_zones = {"A", "B"}
    attention = sets.attention_set({"A": ("I1", "I2"), "B": ()})
    unmeasured = sets.unmeasured_set({"A": 0.1, "B": -1.0}, set())
    assert attention == frozenset({"A"})
    assert unmeasured == frozenset({"B"})
    assert sets.complement(all_zones, attention, unmeasured) == frozenset()


def test_attention_set_needs_two_indicators() -> None:
    assert sets.attention_set({"A": ("I1",), "B": ("I1", "I4")}) == frozenset({"B"})


def test_plan_difference_splits_newly_flagged_and_relieved() -> None:
    newly, relieved = sets.plan_difference({"EXIT_A"}, {"EXIT_B"})
    assert newly == frozenset({"EXIT_B"})
    assert relieved == frozenset({"EXIT_A"})


@settings(max_examples=20)
@given(st.lists(st.tuples(st.floats(-50, 50), st.floats(-50, 50)), min_size=1, max_size=40))
def test_neighbourhood_matches_brute_force(points: list[tuple[float, float]]) -> None:
    radius = 12.0
    for index, target in enumerate(points):
        expected = tuple(
            sorted(
                other
                for other, candidate in enumerate(points)
                if math.dist(target, candidate) <= radius
            )
        )
        assert sets.neighbourhood(points, index, radius) == expected


def test_unmeasured_uses_the_configured_stale_limit() -> None:
    assert sets.unmeasured_set({"A": 4.9}, set()) == frozenset()
    assert sets.unmeasured_set({"A": 5.1}, set(), DEFAULT_THRESHOLDS) == frozenset({"A"})
