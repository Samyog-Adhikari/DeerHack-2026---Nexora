"""Hardware ingest contract: auth, validation, provenance and deduplication."""

from __future__ import annotations

from fastapi.testclient import TestClient

TOKEN = "test-device-token"


def packet(**overrides: object) -> dict[str, object]:
    body: dict[str, object] = {
        "device_id": "node-door-1",
        "sequence_id": 1,
        "door_id": "door1",
        "count_in": 3,
        "count_out": 0,
        "interval_ms": 1000,
        "sensor_ok": True,
        "uptime_s": 42,
    }
    body.update(overrides)
    return body


def send(client: TestClient, **overrides: object):
    return client.post(
        "/api/v1/hw/reading", json=packet(**overrides), headers={"X-Device-Token": TOKEN}
    )


def test_ingest_is_refused_when_no_token_is_configured(api: TestClient) -> None:
    response = api.post("/api/v1/hw/reading", json=packet())

    assert response.status_code == 503
    assert "SAJAK_DEVICE_TOKEN" in response.json()["detail"]


def test_ingest_requires_the_configured_token(api_with_token: TestClient) -> None:
    missing = api_with_token.post("/api/v1/hw/reading", json=packet())
    assert missing.status_code == 401

    wrong = api_with_token.post(
        "/api/v1/hw/reading", json=packet(), headers={"X-Device-Token": "nope"}
    )
    assert wrong.status_code == 401


def test_valid_packet_is_measured_and_counted(api_with_token: TestClient) -> None:
    api_with_token.post("/api/v1/sim/control", json={"action": "pause"})

    response = send(api_with_token, sequence_id=10, count_in=4)

    assert response.status_code == 202
    body = response.json()
    assert body["provenance"] == "MEASURED"
    assert body["accepted"] is True
    assert isinstance(body["received_at"], float)

    state = api_with_token.get("/api/v1/state").json()
    entrance = next(zone for zone in state["zones"] if zone["zone_id"] == "ENT")
    assert entrance["provenance"] == "MEASURED"
    assert entrance["occupancy"] == 4
    assert any(source["id"].startswith("hardware:") for source in state["sources"])

    status = api_with_token.get("/api/v1/status").json()
    assert status["persistence"]["tables"]["readings"] == 1
    assert status["persistence"]["last_reading_at"] is not None


def test_duplicate_sequence_is_rejected_and_not_double_counted(
    api_with_token: TestClient,
) -> None:
    api_with_token.post("/api/v1/sim/control", json={"action": "pause"})
    first = send(api_with_token, sequence_id=20, count_in=5)
    assert first.status_code == 202

    second = send(api_with_token, sequence_id=20, count_in=5)

    assert second.status_code == 409
    assert second.json()["detail"]["error"] == "duplicate packet"

    state = api_with_token.get("/api/v1/state").json()
    entrance = next(zone for zone in state["zones"] if zone["zone_id"] == "ENT")
    assert entrance["occupancy"] == 5
    assert api_with_token.get("/api/v1/status").json()["persistence"]["tables"]["readings"] == 1


def test_bad_payloads_are_rejected_before_they_reach_the_engine(
    api_with_token: TestClient,
) -> None:
    assert send(api_with_token, count_in=51).status_code == 422
    assert send(api_with_token, count_in=-1).status_code == 422
    assert send(api_with_token, interval_ms=50).status_code == 422
    assert send(api_with_token, sensor_ok="maybe").status_code == 422
    assert send(api_with_token, door_id="door9").status_code == 422
    assert send(api_with_token, extra_field=1).status_code == 422


def test_a_faulty_sensor_is_reported_as_a_fault(api_with_token: TestClient) -> None:
    api_with_token.post("/api/v1/sim/control", json={"action": "pause"})

    response = send(api_with_token, sequence_id=30, sensor_ok=False, count_in=0)

    assert response.status_code == 202
    state = api_with_token.get("/api/v1/state").json()
    hardware = [source for source in state["sources"] if source["id"].startswith("hardware:")]
    assert hardware and hardware[0]["link"] == "fault"
