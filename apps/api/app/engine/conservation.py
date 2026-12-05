from dataclasses import dataclass


@dataclass(frozen=True)
class Conservation:
    """Result of the conservation check: current = previous + entered - exited."""

    ok: bool
    delta: int
    expected: int
    described: str


def check(previous_total: int, current_total: int, entered: int, exited: int) -> Conservation:
    expected = previous_total + entered - exited
    delta = current_total - expected
    described = (
        f"{current_total} = {previous_total} + {entered} in - {exited} out"
        if delta == 0
        else f"{current_total} != {expected} (delta {delta})"
    )
    return Conservation(ok=delta == 0, delta=delta, expected=expected, described=described)
