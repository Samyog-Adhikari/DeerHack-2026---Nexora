from app.config import DEFAULT_THRESHOLDS
from app.engine import attention


def test_zone_joins_at_two_indicators() -> None:
    state = attention.AttentionState()
    joined = attention.update(state, ("I1", "I3"), 0.0)
    assert joined.in_a
    assert attention.transitioned(state, joined)


def test_one_indicator_is_not_enough() -> None:
    state = attention.AttentionState()
    assert not attention.update(state, ("I1",), 0.0).in_a


def test_zone_stays_in_the_set_until_the_all_clear_window() -> None:
    joined = attention.AttentionState(in_a=True)
    still = attention.update(joined, (), 5.0)
    assert still.in_a
    assert still.clear_since == 5.0

    held = attention.update(still, (), 5.0 + DEFAULT_THRESHOLDS.attention_clear_s - 0.5)
    assert held.in_a

    left = attention.update(held, (), 5.0 + DEFAULT_THRESHOLDS.attention_clear_s)
    assert not left.in_a
    assert left.clear_since is None


def test_any_indicator_again_resets_the_clear_timer() -> None:
    state = attention.AttentionState(in_a=True, clear_since=2.0)
    back = attention.update(state, ("I2",), 10.0)
    assert back.in_a
    assert back.clear_since is None
