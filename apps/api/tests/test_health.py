"""API surface tests: health, status, static root and CORS scope."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"]
    assert body["version"]


def test_status_reports_api_and_persistence_mode() -> None:
    response = client.get("/api/v1/status")

    assert response.status_code == 200
    body = response.json()
    assert body["api_prefix"] == "/api/v1"
    assert body["persistence"]["backend"].startswith("sqlite3")
    assert body["persistence"]["mode"] == "initialized"
    assert body["persistence"]["in_memory"] is False
    assert body["streaming"]["mode"] == "initialized"
    assert "SIMULATED" in body["provenance_note"]
    assert "ASSUMPTION" in body["provenance_note"]


def test_root_serves_the_static_frontend() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "SAJAK" in response.text


def test_static_mount_does_not_swallow_api_paths() -> None:
    health = client.get("/health")

    assert health.status_code == 200
    assert health.headers["content-type"].startswith("application/json")


def test_cors_allows_loopback_development_origin() -> None:
    response = client.get("/health", headers={"Origin": "http://127.0.0.1:3000"})

    assert response.headers.get("access-control-allow-origin") == "http://127.0.0.1:3000"


def test_cors_does_not_allow_a_foreign_origin() -> None:
    response = client.get("/health", headers={"Origin": "https://example.com"})

    assert "access-control-allow-origin" not in response.headers


def test_websocket_accepts_and_answers_ping() -> None:
    with client.websocket_connect("/api/v1/ws") as socket:
        hello = socket.receive_json()
        assert hello["type"] == "hello"
        assert hello["stream"] == "initialized"
        assert socket.receive_json()["type"] == "state"

        socket.send_json({"type": "ping"})
        assert socket.receive_json() == {"type": "pong"}
