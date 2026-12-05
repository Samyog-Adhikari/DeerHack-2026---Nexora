"""Tests for deterministic fixed-seed replay and replay endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.sim.replay import REPLAY_DIR, run_fixed_seed_session
from app.venue.loader import load_venue


@pytest.mark.parametrize("scenario_id", ["S1", "S2", "S3", "S5"])
def test_conservation_holds_across_all_scenarios(scenario_id: str) -> None:
    venue = load_venue()
    session = run_fixed_seed_session(venue, scenario_id, duration_s=30.0, seed=42)
    assert session["frames"]
    for frame in session["frames"]:
        assert frame["integrity"]["ok"] is True
        assert frame["integrity"]["delta"] == 0.0


def test_fixed_seed_session_is_deterministic() -> None:
    venue = load_venue()
    first = run_fixed_seed_session(venue, "S2", duration_s=30.0, seed=42)
    second = run_fixed_seed_session(venue, "S2", duration_s=30.0, seed=42)
    assert first == second
    assert len(first["frames"]) == 30
    assert first["frames"][-1]["t"] == 30.0


def test_s2_replay_file_exists_and_controls_work_offline(api: TestClient) -> None:
    assert (REPLAY_DIR / "s2-entry-surge.json").is_file()

    listing = api.get("/api/v1/replay")
    assert listing.status_code == 200
    assert listing.json()["label"] == "REPLAY / SIMULATED"
    ids = [item["replay_id"] for item in listing.json()["replays"]]
    assert "s2-entry-surge" in ids

    loaded = api.post("/api/v1/replay/load", json={"replay_id": "s2-entry-surge"})
    assert loaded.status_code == 200
    assert loaded.json()["mode"] == "REPLAY"
    assert loaded.json()["provenance"] == "SIMULATED"
    assert loaded.json()["replay"]["mode_label"] == "REPLAY / SIMULATED"
    assert loaded.json()["replay"]["index"] == 0

    stepped = api.post("/api/v1/replay/control", json={"action": "step"})
    assert stepped.status_code == 200
    assert stepped.json()["replay"]["index"] == 1

    reset = api.post("/api/v1/replay/control", json={"action": "reset"})
    assert reset.status_code == 200
    assert reset.json()["replay"]["index"] == 0

    exited = api.post("/api/v1/replay/control", json={"action": "exit"})
    assert exited.status_code == 200
    assert exited.json()["mode"] == "SIMULATED"
    assert exited.json()["replay"] is None
