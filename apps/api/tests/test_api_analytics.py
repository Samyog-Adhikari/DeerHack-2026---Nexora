"""Tests for event analytics, CSV export, and printable HTML report."""

from __future__ import annotations

import csv
import io

import pytest
from fastapi.testclient import TestClient


def _seed_known_event(api: TestClient) -> str:
    store = api.app.state.store
    event_id = "demo-event"

    # 3 readings over 120 s (shorter than 5 minutes): 15 in at door1, 4 out at exitA
    store.record_reading(
        event_id=event_id,
        received_at=1000.0,
        device_id="dev-1",
        sequence_id=1,
        door_id="door1",
        count_in=10,
        count_out=0,
        interval_ms=5000,
        sensor_ok=True,
        uptime_s=10,
        provenance="MEASURED",
    )
    store.record_reading(
        event_id=event_id,
        received_at=1120.0,
        device_id="dev-1",
        sequence_id=2,
        door_id="door1",
        count_in=5,
        count_out=0,
        interval_ms=5000,
        sensor_ok=True,
        uptime_s=130,
        provenance="MEASURED",
    )
    store.record_reading(
        event_id=event_id,
        received_at=1130.0,
        device_id="dev-2",
        sequence_id=1,
        door_id="exitA",
        count_in=4,
        count_out=0,
        interval_ms=5000,
        sensor_ok=True,
        uptime_s=140,
        provenance="MEASURED",
    )

    # Zone snapshots at t=0, t=5, t=10
    store.insert_snapshot(
        event_id=event_id,
        t=0.0,
        zones=[
            {
                "zone_id": "ENT",
                "occupancy": 2,
                "density": 0.08,
                "in_attention": False,
                "in_unmeasured": False,
                "provenance": "SIMULATED",
            },
            {
                "zone_id": "HALL",
                "occupancy": 10,
                "density": 0.06,
                "in_attention": False,
                "in_unmeasured": False,
                "provenance": "SIMULATED",
            },
        ],
    )
    store.insert_snapshot(
        event_id=event_id,
        t=5.0,
        zones=[
            {
                "zone_id": "ENT",
                "occupancy": 8,
                "density": 0.33,
                "in_attention": True,
                "in_unmeasured": False,
                "provenance": "SIMULATED",
            },
            {
                "zone_id": "HALL",
                "occupancy": 20,
                "density": 0.12,
                "in_attention": False,
                "in_unmeasured": False,
                "provenance": "SIMULATED",
            },
        ],
    )
    store.insert_snapshot(
        event_id=event_id,
        t=10.0,
        zones=[
            {
                "zone_id": "ENT",
                "occupancy": 14,
                "density": 0.58,
                "in_attention": True,
                "in_unmeasured": False,
                "provenance": "SIMULATED",
            },
            {
                "zone_id": "HALL",
                "occupancy": 30,
                "density": 0.19,
                "in_attention": False,
                "in_unmeasured": False,
                "provenance": "SIMULATED",
            },
        ],
    )
    return event_id


def test_analytics_does_not_fabricate_missing_readings(api: TestClient) -> None:
    res = api.get("/api/v1/analytics/latest")
    assert res.status_code == 200
    body = res.json()
    assert body["attendance"]["value"] is None
    assert body["attendance"]["provenance"] == "NONE"
    assert body["peak_arrival_window"]["value"] is None


def test_analytics_computes_metrics_from_known_fixture(api: TestClient) -> None:
    event_id = _seed_known_event(api)

    res = api.get(f"/api/v1/analytics/{event_id}")
    assert res.status_code == 200
    body = res.json()

    assert body["attendance"]["value"] == 11  # 15 entries - 4 exits
    assert body["attendance"]["entries"] == 15
    assert body["attendance"]["exits"] == 4
    assert body["attendance"]["provenance"] == "MEASURED"
    assert body["attendance"]["assumption"].startswith("ASSUMPTION")

    peak = body["peak_arrival_window"]
    assert peak["value"] == 15
    assert peak["is_shorter_than_5_min"] is True
    assert peak["window_s"] == pytest.approx(120.0)
    assert "shorter than 5 min" in peak["window_label"]

    zones = {z["zone_id"]: z for z in body["zones"]}
    assert zones["ENT"]["avg_occupancy"] == pytest.approx(8.0)
    assert zones["ENT"]["peak_occupancy"] == 14
    assert zones["ENT"]["time_in_attention_s"] == pytest.approx(5.0)
    assert zones["HALL"]["avg_occupancy"] == pytest.approx(20.0)
    assert zones["HALL"]["peak_occupancy"] == 30

    assert body["queue"]["peak_queue"] == 14
    assert body["queue"]["trend"] == "rising"
    assert body["attention"]["total_zone_attention_s"] == pytest.approx(5.0)


def test_readings_csv_export_matches_persisted_rows(api: TestClient) -> None:
    event_id = _seed_known_event(api)
    res = api.get(f"/api/v1/analytics/{event_id}/readings.csv")
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]

    rows = list(csv.reader(io.StringIO(res.text)))
    assert rows[0] == [
        "id",
        "event_id",
        "received_at",
        "device_id",
        "sequence_id",
        "door_id",
        "count_in",
        "count_out",
        "interval_ms",
        "sensor_ok",
        "uptime_s",
        "provenance",
    ]
    assert len(rows) == 4  # header + 3 readings
    assert rows[1][5] == "door1"
    assert rows[1][6] == "10"
    assert rows[3][5] == "exitA"


def test_printable_html_report_includes_legend_and_limits_box(api: TestClient) -> None:
    _seed_known_event(api)
    res = api.get("/api/v1/analytics/latest/report.html")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]
    assert (
        "Prototype; values may be SIMULATED/ESTIMATED; "
        "assumptions are configurable; not a certified safety product."
    ) in res.text
    assert "Provenance" in res.text
    assert "MEASURED" in res.text
