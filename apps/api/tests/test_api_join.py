"""Tests for minimal anonymous phone join, consent rejection, and session expiry."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.sim.participants import ParticipantRegistry


def test_join_without_consent_is_rejected(api: TestClient) -> None:
    res = api.post(
        "/api/v1/join",
        json={
            "venue_id": "demo-venue",
            "event_id": "demo-event",
            "consent": False,
            "zone_id": "ENT",
            "mode": "manual",
        },
    )
    assert res.status_code == 422
    assert "consent" in res.json()["detail"].lower()


def test_join_rejects_gps_mode_in_two_hour_build(api: TestClient) -> None:
    res = api.post(
        "/api/v1/join",
        json={
            "venue_id": "demo-venue",
            "event_id": "demo-event",
            "consent": True,
            "zone_id": "HALL",
            "mode": "gps",
        },
    )
    assert res.status_code == 422


def test_join_with_consent_creates_simulated_anonymous_session(api: TestClient) -> None:
    res = api.post(
        "/api/v1/join",
        json={
            "venue_id": "demo-venue",
            "event_id": "demo-event",
            "consent": True,
            "zone_id": "HALL",
            "mode": "manual",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["participant_id"].startswith("p-")
    assert body["zone_id"] == "HALL"
    assert body["provenance"] == "SIMULATED"

    listed = api.get("/api/v1/participants").json()
    assert listed["count"] == 1
    assert listed["provenance"] == "SIMULATED"

    hb = api.post(
        f"/api/v1/join/{body['participant_id']}/heartbeat",
        json={"zone_id": "EXIT_A", "mode": "manual"},
    )
    assert hb.status_code == 200
    assert hb.json()["zone_id"] == "EXIT_A"

    left = api.delete(f"/api/v1/join/{body['participant_id']}")
    assert left.status_code == 200
    assert api.get("/api/v1/participants").json()["count"] == 0


def test_join_page_is_served(api: TestClient) -> None:
    res = api.get("/join/")
    assert res.status_code == 200
    assert "SAJAK Venue Join" in res.text
    assert "SIMULATED" in res.text


def test_participant_expiry_and_cleanup() -> None:
    registry = ParticipantRegistry(ttl_s=30.0)
    session = registry.join("ENT", now=100.0)
    assert len(registry.list_active(now=120.0)) == 1
    assert registry.heartbeat(session.participant_id, "HALL", now=120.0) is not None
    # Extended to 120 + 30 = 150
    assert len(registry.list_active(now=149.0)) == 1
    assert len(registry.list_active(now=150.0)) == 0
    assert registry.heartbeat(session.participant_id, "HALL", now=151.0) is None
