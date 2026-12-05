import dataclasses

from app.config import LABELS, Thresholds


def test_every_threshold_carries_an_assumption_label() -> None:
    missing = [f.name for f in dataclasses.fields(Thresholds) if f.name not in LABELS]
    assert not missing, f"thresholds without an ASSUMPTION label: {missing}"


def test_assumption_labels_say_they_are_assumptions() -> None:
    assert all("ASSUMPTION" in text for text in LABELS.values())
