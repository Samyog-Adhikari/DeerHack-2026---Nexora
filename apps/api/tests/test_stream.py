"""WebSocket contract and runtime lifecycle."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_websocket_sends_hello_state_and_pong(api: TestClient) -> None:
    with api.websocket_connect("/api/v1/ws") as socket:
        hello = socket.receive_json()
        assert hello["type"] == "hello"
        assert hello["stream"] == "initialized"
        assert hello["provenance"] == "SIMULATED"

        state = socket.receive_json()
        assert state["type"] == "state"
        assert len(state["zones"]) == 5
        assert state["simulator"]["event_id"] == hello["event_id"]

        socket.send_json({"type": "ping"})
        assert socket.receive_json() == {"type": "pong"}


def test_disconnect_is_cleaned_up(api: TestClient) -> None:
    with api.websocket_connect("/api/v1/ws") as socket:
        socket.receive_json()
        socket.receive_json()
        assert api.get("/api/v1/status").json()["streaming"]["subscribers"] == 1

    for _ in range(50):
        if api.get("/api/v1/status").json()["streaming"]["subscribers"] == 0:
            break
        time.sleep(0.02)
    assert api.get("/api/v1/status").json()["streaming"]["subscribers"] == 0


def test_lifespan_starts_and_stops_the_runtime(tmp_path: Path) -> None:
    app = create_app(Settings(database_path=tmp_path / "db.sqlite", device_token=None))

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        task = app.state.runtime._task
        assert task is not None
        assert not task.done()

    assert app.state.runtime._task is None
