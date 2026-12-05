from collections.abc import Sequence
from dataclasses import dataclass

from app.config import DEFAULT_THRESHOLDS, Thresholds

MIN_INDICATORS = 2


@dataclass(frozen=True)
class AttentionState:
    """Whether a zone is in the attention set and since when it is all-clear."""

    in_a: bool = False
    clear_since: float | None = None


def update(
    state: AttentionState,
    indicators: Sequence[str],
    now: float,
    thresholds: Thresholds = DEFAULT_THRESHOLDS,
) -> AttentionState:
    """Join at >= 2 indicators; leave only after the clear window with none."""
    if len(indicators) >= MIN_INDICATORS:
        return AttentionState(in_a=True, clear_since=None)

    if not state.in_a:
        return state

    if indicators:
        # Any indicator still above its threshold restarts the all-clear clock.
        return AttentionState(in_a=True, clear_since=None)

    since = now if state.clear_since is None else state.clear_since
    if now - since >= thresholds.attention_clear_s:
        return AttentionState(in_a=False, clear_since=None)
    return AttentionState(in_a=True, clear_since=since)


def transitioned(old: AttentionState, new: AttentionState) -> bool:
    return old.in_a != new.in_a
