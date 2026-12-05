"""Acceptance tests for POST /api/v1/plan/evaluate and POST /api/v1/plan/approve."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_s5_staffing_acceptance_example(api: TestClient) -> None:
    """S5: 20 arrivals/min, 4/staff/min, 3 staff -> 12/min service, +8/min growth, 5 needed (+2)."""
    assert api.post("/api/v1/sim/scenario", json={"scenario": "S5"}).status_code == 200
    assert api.post("/api/v1/sim/control", json={"action": "pause"}).status_code == 200

    res = api.post("/api/v1/plan/evaluate", json={})
    assert res.status_code == 200
    body = res.json()

    assert body["label"] == "scenario for review under stated assumptions"
    assert body["plan_split"] == pytest.approx([0.6, 0.4])
    assert body["baseline_split"] == pytest.approx([0.5, 0.5])
    assert body["assumptions"]
    assert all(label.startswith("ASSUMPTION") for label in body["assumptions"].values())

    suggestion = body["suggested_staff"][0]
    assert suggestion["conn_id"] == "door2"
    assert suggestion["arrival_per_min"] == pytest.approx(20.0)
    assert suggestion["per_staff_rate_pm"] == pytest.approx(4.0)
    assert suggestion["current"] == 3
    assert suggestion["baseline_service_pm"] == pytest.approx(12.0)
    assert suggestion["projected_service_pm"] == pytest.approx(12.0)
    assert suggestion["baseline_growth_pm"] == pytest.approx(8.0)
    assert suggestion["projected_growth_pm"] == pytest.approx(8.0)
    assert suggestion["needed"] == 5
    assert suggestion["delta"] == 2
    assert suggestion["label"] == "suggestion for human review"


def test_plan_evaluate_staff_override_caps_at_connection_throughput(api: TestClient) -> None:
    assert api.post("/api/v1/sim/scenario", json={"scenario": "S5"}).status_code == 200
    assert api.post("/api/v1/sim/control", json={"action": "pause"}).status_code == 200

    # door2 capacity_pps = 0.8 -> 48/min cap; 15 staff * 4 = 60 -> capped at 48/min
    res = api.post("/api/v1/plan/evaluate", json={"registration_staff": 15})
    assert res.status_code == 200
    suggestion = res.json()["suggested_staff"][0]
    assert suggestion["current"] == 3
    assert suggestion["evaluated_staff"] == 15
    assert suggestion["capacity_per_min"] == pytest.approx(48.0)
    assert suggestion["projected_service_pm"] == pytest.approx(48.0)
    assert suggestion["projected_growth_pm"] == pytest.approx(20.0 - 48.0)
    assert suggestion["capped_by_capacity"] is True


def test_plan_comparison_set_differences_and_live_state_unchanged(api: TestClient) -> None:
    assert api.post("/api/v1/sim/scenario", json={"scenario": "S5"}).status_code == 200
    assert api.post("/api/v1/sim/control", json={"action": "pause"}).status_code == 200
    # With 0.15 pps = 9/min and inflow 20/min:
    # baseline 10/min each (both flagged), 90/10 -> 18/2 (EXIT_B relieved).
    for conn_id in ("exitA", "exitB"):
        res = api.post("/api/v1/sim/capacity", json={"conn_id": conn_id, "capacity_pps": 0.15})
        assert res.status_code == 200

    before_state = api.get("/api/v1/state").json()
    before_queue = api.get("/api/v1/queue").json()

    res = api.post(
        "/api/v1/plan/evaluate",
        json={"split": [0.9, 0.1], "registration_staff": 5, "inflow_per_min": 20.0},
    )
    assert res.status_code == 200
    body = res.json()

    base_att = set(body["baseline_attention"])
    plan_att = set(body["plan_attention"])
    assert base_att == {"EXIT_A", "EXIT_B"}
    assert plan_att == {"EXIT_A"}
    assert set(body["newly_flagged"]) == plan_att - base_att == set()
    assert set(body["relieved"]) == base_att - plan_att == {"EXIT_B"}

    # Live state and staff remain untouched
    after_state = api.get("/api/v1/state").json()
    after_queue = api.get("/api/v1/queue").json()
    assert after_state["zones"] == before_state["zones"]
    assert after_state["set_a"] == before_state["set_a"]
    assert after_queue["queue"][0]["staff"] == before_queue["queue"][0]["staff"] == 3


def test_plan_approve_writes_one_audit_row_and_has_no_side_effects(api: TestClient) -> None:
    assert api.post("/api/v1/sim/control", json={"action": "pause"}).status_code == 200
    store = api.app.state.store
    before_counts = store.counts()
    before_state = api.get("/api/v1/state").json()

    res = api.post(
        "/api/v1/plan/approve",
        json={
            "message": "Approve 60/40 split and 5 staff for review",
            "split": [0.6, 0.4],
            "registration_staff": 5,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["approved"] is True
    assert body["audit_only"] is True
    assert body["action"] == "plan_approved_for_review"
    assert "Logged for review; no action was sent" in body["note"]

    after_counts = store.counts()
    assert after_counts["audit_log"] == before_counts["audit_log"] + 1
    for table in ("events", "readings", "device_sequences", "zone_snapshots"):
        assert after_counts[table] == before_counts[table]

    latest_audit = store.list_audit(limit=1)[0]
    assert latest_audit["action"] == "plan_approved_for_review"
    assert latest_audit["details"]["message"] == "Approve 60/40 split and 5 staff for review"

    after_state = api.get("/api/v1/state").json()
    assert after_state["zones"] == before_state["zones"]
    assert after_state["simulator"]["status"] == "paused"
