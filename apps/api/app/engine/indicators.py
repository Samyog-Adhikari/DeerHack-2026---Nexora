from collections.abc import Sequence
from dataclasses import dataclass

from app.config import DEFAULT_THRESHOLDS, Thresholds

INDICATOR_NAMES: dict[str, str] = {
    "I1": "growth — occupancy rose across consecutive windows",
    "I2": "density — at or above the reference density ratio",
    "I3": "imbalance — more arrivals than departures",
    "I4": "queue — longer than the configured queue length",
}


@dataclass(frozen=True)
class IndicatorInputs:
    """Everything an indicator decision needs, in one value object."""

    growth_samples: tuple[int, ...]
    density: float
    reference_density: float
    arrivals_30s: int
    departures_30s: int
    queue: int
    queue_limit: int
    # Optional: arrivals over the window divided by what the service point can
    # actually serve. Zero means "not a service point", so the ratio is skipped.
    service_30s: int = 0


def growth_fired(samples: Sequence[int], windows: int) -> bool:
    """I1: occupancy strictly higher in each of the last `windows` + 1 samples."""
    if len(samples) < windows + 1:
        return False
    tail = samples[-(windows + 1) :]
    return all(tail[i + 1] > tail[i] for i in range(len(tail) - 1))


def imbalance_ratio(arrivals_30s: int, departures_30s: int) -> float:
    return arrivals_30s / max(departures_30s, 1)


def evaluate(
    inputs: IndicatorInputs, thresholds: Thresholds = DEFAULT_THRESHOLDS
) -> tuple[str, ...]:
    """Every indicator that is currently above its threshold, in fixed order."""
    fired: list[str] = []
    if growth_fired(inputs.growth_samples, thresholds.growth_windows):
        fired.append("I1")

    reference = max(inputs.reference_density, 0.0)
    if reference > 0 and inputs.density >= thresholds.density_ratio * reference:
        fired.append("I2")

    if inputs.arrivals_30s >= 1 and (
        imbalance_ratio(inputs.arrivals_30s, inputs.departures_30s) > thresholds.imbalance_ratio
        or (
            inputs.service_30s >= 1
            and (inputs.arrivals_30s / inputs.service_30s) > thresholds.imbalance_ratio
        )
    ):
        fired.append("I3")

    if inputs.queue > inputs.queue_limit:
        fired.append("I4")

    return tuple(fired)
