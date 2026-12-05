"""State, queue, venue and status endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_state_returns_labelled_engine_output(api: TestClient) -> None:
    response = api.get("/api/v1/state")

    assert response.status_code == 200
    body = response.json()
    assert len(body["zones"]) == 5
    assert {zone["zone_id"] for zone in body["zones"]} == {
        "OUT",
        "ENT",
        "HALL",
        "EXIT_A",
        "EXIT_B",
    }
    assert body["integrity"]["ok"] is True
    assert body["simulator"]["scenario"] in {"S1", "S2", "S3", "S5"}
    for zone in body["zones"]:
        assert zone["provenance"] in {"MEASURED", "ESTIMATED", "SIMULATED"}
        assert zone["quality"] in {"valid", "suspect", "stale"}
        assert zone["age_s"] >= 0


def test_queue_reports_the_service_point(api: TestClient) -> None:
    response = api.get("/api/v1/queue")

    assert response.status_code == 200
    body = response.json()
    points = {point["conn_id"]: point for point in body["queue"]}
    assert "door2" in points
    point = points["door2"]
    for field in ("arrival_per_min", "service_per_min", "growth_per_min", "queue", "wait_s"):
        assert field in point
    assert point["staff"] == 3
    assert point["per_staff_rate_pm"] == 4
    assert point["provenance"] == "SIMULATED"
    assert "ASSUMPTION" in body["note"]


def test_demo_venue_is_served_with_assumption_labels(api: TestClient) -> None:
    response = api.get("/api/v1/venues/demo")

    assert response.status_code == 200
    body = response.json()
    assert body["venue_id"] == "demo-venue"
    assert len(body["zones"]) == 5
    assert body["assumptions"]
    assert all(label.startswith("ASSUMPTION") for label in body["assumptions"].values())


def test_status_reports_simulator_persistence_and_subscribers(api: TestClient) -> None:
    response = api.get("/api/v1/status")

    assert response.status_code == 200
    body = response.json()
    assert body["persistence"]["mode"] == "initialized"
    assert body["persistence"]["tables"]["events"] >= 1
    assert body["streaming"]["mode"] == "initialized"
    assert body["streaming"]["subscribers"] == 0
    assert body["simulator"]["provenance"] == "SIMULATED"
    assert body["zones_measured"] == 0
    assert body["device_token_configured"] is False


def test_audit_timeline_is_empty_or_a_list(api: TestClient) -> None:
    response = api.get("/api/v1/audit")

    assert response.status_code == 200
    assert isinstance(response.json()["entries"], list)


@pytest.mark.parametrize("limit", [0, 501])
def test_audit_rejects_out_of_range_limits(api: TestClient, limit: int) -> None:
    assert api.get(f"/api/v1/audit?limit={limit}").status_code == 422
