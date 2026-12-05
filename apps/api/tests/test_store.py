"""SQLite repository: schema, idempotent seed, dedupe and restart recovery."""

from __future__ import annotations

from pathlib import Path

from app.config import Settings
from app.main import create_app
from app.store.sqlite import DEMO_EVENT_ID, SqliteStore


def reading(sequence_id: int) -> dict:
    return {
        "event_id": DEMO_EVENT_ID,
        "received_at": 1000.0 + sequence_id,
        "device_id": "node-door-1",
        "sequence_id": sequence_id,
        "door_id": "door1",
        "count_in": 2,
        "count_out": 0,
        "interval_ms": 1000,
        "sensor_ok": True,
        "uptime_s": sequence_id,
    }


def test_schema_is_created_and_seed_is_idempotent(tmp_path: Path) -> None:
    store = SqliteStore(tmp_path / "sajak.db")

    assert store.counts() == {
        "events": 0,
        "readings": 0,
        "device_sequences": 0,
        "zone_snapshots": 0,
        "audit_log": 0,
    }

    assert store.seed_demo_event() == DEMO_EVENT_ID
    assert store.seed_demo_event() == DEMO_EVENT_ID
    assert store.counts()["events"] == 1


def test_repeated_sequence_is_a_duplicate(tmp_path: Path) -> None:
    store = SqliteStore(tmp_path / "sajak.db")

    first_id, first_duplicate = store.record_reading(**reading(1))
    second_id, second_duplicate = store.record_reading(**reading(1))

    assert first_id is not None and first_duplicate is False
    assert second_id is None and second_duplicate is True
    assert store.counts()["readings"] == 1
    assert store.counts()["device_sequences"] == 1


def test_audit_and_snapshots_survive_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "sajak.db"
    store = SqliteStore(path)
    store.audit(t=1.0, actor="operator", action="sim_start", details={"speed": 1})
    store.insert_snapshot(
        event_id=DEMO_EVENT_ID,
        t=1.0,
        zones=[
            {
                "zone_id": "ENT",
                "occupancy": 2,
                "density": 0.08,
                "in_attention": False,
                "in_unmeasured": False,
                "provenance": "SIMULATED",
            }
        ],
    )

    reopened = SqliteStore(path)

    assert [entry["action"] for entry in reopened.list_audit()] == ["sim_start"]
    assert reopened.snapshot_times() == [1.0]
    assert reopened.counts()["zone_snapshots"] == 1


def test_create_app_initializes_the_configured_database(tmp_path: Path) -> None:
    database = tmp_path / "api.db"
    app = create_app(Settings(database_path=database, device_token=None))

    assert database.is_file()
    assert app.state.store.counts()["events"] == 1
    assert app.state.runtime.event_id == DEMO_EVENT_ID
    assert app.state.store.events()[0]["scenario"] == "S1"
