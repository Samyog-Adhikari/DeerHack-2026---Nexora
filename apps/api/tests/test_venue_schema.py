import copy
import json
from collections.abc import Callable
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.venue import Venue
from app.venue.loader import DEFAULT_VENUE_PATH, load_venue


def base_payload() -> dict:
    return json.loads(Path(DEFAULT_VENUE_PATH).read_text(encoding="utf-8"))


def _duplicate_zone(payload: dict) -> None:
    payload["zones"].append(copy.deepcopy(payload["zones"][0]))


def _unknown_zone_reference(payload: dict) -> None:
    payload["connections"][0]["to_zone"] = "NOWHERE"


def _zero_area(payload: dict) -> None:
    payload["zones"][1]["area_m2"] = 0


def _zero_reference_density(payload: dict) -> None:
    payload["zones"][1]["reference_density"] = 0


def _zero_capacity(payload: dict) -> None:
    payload["connections"][0]["capacity_pps"] = -1


def _duplicate_connection(payload: dict) -> None:
    payload["connections"].append(copy.deepcopy(payload["connections"][0]))


def _label_claims_safety(payload: dict) -> None:
    payload["assumptions"]["door1.capacity_pps"] = "safe limit"


def _no_source(payload: dict) -> None:
    for zone in payload["zones"]:
        if zone["kind"] == "source":
            zone["kind"] = "hall"


def _no_exit(payload: dict) -> None:
    for zone in payload["zones"]:
        if zone["kind"] == "exit":
            zone["kind"] = "hall"


def _unreachable_zone(payload: dict) -> None:
    payload["zones"].append(
        {
            "zone_id": "ORPHAN",
            "name": "Orphan",
            "kind": "hall",
            "area_m2": 10,
            "reference_density": 1.0,
            "jam_density": 4.0,
            "layout": {"x": 0, "y": 0, "w": 2, "h": 2},
        }
    )


CASES: list[tuple[str, Callable[[dict], None], str]] = [
    ("duplicate zone id", _duplicate_zone, "duplicate zone_id"),
    ("connection references a missing zone", _unknown_zone_reference, "to_zone"),
    ("zero area", _zero_area, "area_m2"),
    ("zero reference density", _zero_reference_density, "reference_density"),
    ("negative capacity", _zero_capacity, "capacity_pps"),
    ("no source zone", _no_source, "source"),
    ("no exit zone", _no_exit, "exit"),
    ("unreachable zone", _unreachable_zone, "not reachable"),
    ("duplicate connection id", _duplicate_connection, "duplicate conn_id"),
    ("assumption label claims a safety limit", _label_claims_safety, "ASSUMPTION"),
]


def test_the_demo_venue_passes_validation() -> None:
    venue = load_venue()
    assert venue.venue_id == "demo-venue"
    assert venue.zone("HALL").area_m2 == 160
    assert len(venue.zones) == 5


def test_every_configurable_value_carries_an_assumption_label() -> None:
    venue = load_venue()

    assert venue.unlabelled_config() == ()
    assert venue.assumptions
    for key, label in venue.assumptions.items():
        assert label.startswith("ASSUMPTION"), key
        assert "safe" not in label.lower(), key


@pytest.mark.parametrize(("name", "mutate", "expected"), CASES, ids=[c[0] for c in CASES])
def test_each_rule_fails_with_its_field_named(
    name: str, mutate: Callable[[dict], None], expected: str
) -> None:
    payload = base_payload()
    mutate(payload)
    with pytest.raises(ValidationError) as error:
        Venue.model_validate(payload)
    assert expected in str(error.value), name
