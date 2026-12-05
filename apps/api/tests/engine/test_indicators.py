from dataclasses import replace

import pytest

from app.config import DEFAULT_THRESHOLDS
from app.engine import indicators


def inputs(**overrides: object) -> indicators.IndicatorInputs:
    base = indicators.IndicatorInputs(
        growth_samples=(1, 2, 3, 4),
        density=1.0,
        reference_density=2.0,
        arrivals_30s=10,
        departures_30s=10,
        queue=0,
        queue_limit=8,
    )
    return replace(base, **overrides)


def test_i1_growth_needs_three_consecutive_rising_windows() -> None:
    assert "I1" in indicators.evaluate(inputs(growth_samples=(4, 5, 6, 7)))
    assert "I1" not in indicators.evaluate(inputs(growth_samples=(4, 6, 5, 7)))
    assert "I1" not in indicators.evaluate(inputs(growth_samples=(4, 5, 5, 6)))
    assert "I1" not in indicators.evaluate(inputs(growth_samples=(4, 5, 6)))


def test_i2_density_threshold_is_a_ratio_of_the_reference() -> None:
    assert "I2" in indicators.evaluate(inputs(density=1.4, reference_density=2.0))
    assert "I2" not in indicators.evaluate(inputs(density=1.3, reference_density=2.0))


def test_i3_imbalance_ratio() -> None:
    assert "I3" in indicators.evaluate(inputs(arrivals_30s=30, departures_30s=20))
    assert "I3" not in indicators.evaluate(inputs(arrivals_30s=20, departures_30s=20))


def test_i4_queue_length() -> None:
    assert "I4" in indicators.evaluate(inputs(queue=9, queue_limit=8))
    assert "I4" not in indicators.evaluate(inputs(queue=8, queue_limit=8))


def test_indicators_are_reported_in_fixed_order() -> None:
    fired = indicators.evaluate(
        inputs(density=1.9, reference_density=2.0, arrivals_30s=40, departures_30s=10, queue=20)
    )
    assert fired == ("I1", "I2", "I3", "I4")


def test_thresholds_are_configurable_not_hard_coded() -> None:
    strict = replace(DEFAULT_THRESHOLDS, density_ratio=0.95)
    loose = replace(DEFAULT_THRESHOLDS, density_ratio=0.5)
    case = inputs(density=1.7, reference_density=2.0)
    assert "I2" not in indicators.evaluate(case, strict)
    assert "I2" in indicators.evaluate(case, loose)


def test_growth_window_length_is_configurable() -> None:
    assert not indicators.growth_fired((1, 2, 3, 4), 4)
    assert indicators.growth_fired((1, 2, 3, 4), 3)


@pytest.mark.parametrize(
    ("arrivals", "departures", "expected"),
    [(30, 20, 1.5), (20, 20, 1.0), (5, 0, 5.0)],
)
def test_imbalance_ratio_hand_values(arrivals: int, departures: int, expected: float) -> None:
    assert indicators.imbalance_ratio(arrivals, departures) == pytest.approx(expected)
