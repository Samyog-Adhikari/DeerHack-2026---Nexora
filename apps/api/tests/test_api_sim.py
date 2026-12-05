"""Simulator control endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_unknown_scenario_is_rejected(api: TestClient) -> None:
    assert api.post("/api/v1/sim/scenario", json={"scenario": "S9"}).status_code == 422


def test_scenario_switch_resets_the_run_and_is_audited(api: TestClient) -> None:
    response = api.post("/api/v1/sim/scenario", json={"scenario": "S2"})

    assert response.status_code == 200
    assert response.json()["scenario"] == "S2"
    state = api.get("/api/v1/state").json()
    assert state["simulator"]["scenario"] == "S2"
    actions = [entry["action"] for entry in api.get("/api/v1/audit").json()["entries"]]
    assert "scenario_started" in actions


def test_pause_start_and_reset(api: TestClient) -> None:
    paused = api.post("/api/v1/sim/control", json={"action": "pause"})
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"
    assert api.get("/api/v1/state").json()["simulator"]["status"] == "paused"

    start = api.post("/api/v1/sim/control", json={"action": "start"})
    assert start.json()["status"] == "running"

    reset = api.post("/api/v1/sim/control", json={"action": "reset"})
    assert reset.json()["status"] == "running"
    assert reset.json()["t"] == pytest.approx(0.0)


def test_speed_requires_a_value_and_is_bounded(api: TestClient) -> None:
    assert api.post("/api/v1/sim/control", json={"action": "speed"}).status_code == 422
    assert api.post("/api/v1/sim/control", json={"action": "speed", "speed": 99}).status_code == 422

    response = api.post("/api/v1/sim/control", json={"action": "speed", "speed": 2.5})
    assert response.status_code == 200
    assert response.json()["speed"] == pytest.approx(2.5)


def test_capacity_change_is_applied_and_audited(api: TestClient) -> None:
    unknown = api.post("/api/v1/sim/capacity", json={"conn_id": "door9", "capacity_pps": 0.5})
    assert unknown.status_code == 404

    response = api.post("/api/v1/sim/capacity", json={"conn_id": "exitA", "capacity_pps": 0.4})
    assert response.status_code == 200
    assert response.json()["capacity_pps"] == pytest.approx(0.4)
    actions = [entry["action"] for entry in api.get("/api/v1/audit").json()["entries"]]
    assert "capacity_changed" in actions

    assert (
        api.post("/api/v1/sim/capacity", json={"conn_id": "exitA", "capacity_pps": -1}).status_code
        == 422
    )


def test_approve_writes_only_an_audit_record(api: TestClient) -> None:
    before = len(api.get("/api/v1/audit").json()["entries"])

    response = api.post("/api/v1/plans/approve", json={"message": "Route B for review"})

    assert response.status_code == 200
    assert response.json()["audit_only"] is True
    entries = api.get("/api/v1/audit").json()["entries"]
    assert len(entries) == before + 1
    assert entries[0]["action"] == "plan_approved_for_review"
    assert entries[0]["details"]["message"] == "Route B for review"
