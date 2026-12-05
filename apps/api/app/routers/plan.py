"""Plan evaluation and human-review approval endpoints.

Evaluating a plan clones the current venue state and never mutates the live
simulator. Approval writes a single audit_log entry and performs no operational
action.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.engine import plan_eval
from app.schemas.api import PlanApproveIn, PlanEvaluateIn

router = APIRouter(tags=["plan"])


@router.post("/api/v1/plan/evaluate")
async def evaluate_plan(body: PlanEvaluateIn, request: Request) -> dict:
    venue = request.app.state.venue
    service_ids = {conn.conn_id for conn in venue.service_points()}

    if body.staff:
        for conn_id in body.staff:
            if conn_id not in service_ids:
                raise HTTPException(status_code=404, detail=f"unknown service point {conn_id!r}")
    if body.service_arrivals:
        for conn_id in body.service_arrivals:
            if conn_id not in service_ids:
                raise HTTPException(status_code=404, detail=f"unknown service point {conn_id!r}")

    staff_override: dict[str, int] = {}
    if body.registration_staff is not None:
        for conn_id in service_ids:
            staff_override[conn_id] = body.registration_staff
    if body.staff:
        staff_override.update(body.staff)

    runtime = request.app.state.runtime
    async with runtime.lock:
        inflow_override = body.inflow_per_min
        service_arrivals_override = (
            dict(body.service_arrivals) if body.service_arrivals is not None else None
        )
        warmed_up = runtime.t >= runtime.thresholds.imbalance_window_s
        if not warmed_up and runtime.state.zone_sources.get("ENT", "simulator") == "simulator":
            scenario_rate = runtime.scenario.entry_per_min(runtime.t)
            if inflow_override is None:
                inflow_override = scenario_rate
            if service_arrivals_override is None:
                service_arrivals_override = {conn_id: scenario_rate for conn_id in service_ids}

        result = plan_eval.evaluate(
            runtime.state,
            split=body.split,
            staff_override=staff_override or None,
            inflow_per_min=inflow_override,
            service_arrivals=service_arrivals_override,
        )
    return result.model_dump()


@router.post("/api/v1/plan/approve")
async def approve_plan(body: PlanApproveIn, request: Request) -> dict:
    """Audit-only approval: writes one audit_log entry and changes nothing else."""
    runtime = request.app.state.runtime
    store = request.app.state.store
    async with runtime.lock:
        at = runtime.t
        details: dict[str, object] = {
            "message": body.message,
            "audit_only": True,
        }
        if body.split is not None:
            details["split"] = list(body.split)
        if body.staff is not None:
            details["staff"] = dict(body.staff)
        if body.registration_staff is not None:
            details["registration_staff"] = body.registration_staff

        audit_id = store.audit(
            t=at,
            actor="operator",
            action="plan_approved_for_review",
            venue_id=runtime.venue.venue_id,
            event_id=runtime.event_id,
            details=details,
        )
        await request.app.state.hub.broadcast(
            {
                "type": "event",
                "event": {
                    "t": at,
                    "kind": "plan_approved_for_review",
                    "message": body.message,
                    "details": {"audit_only": True, "audit_id": audit_id},
                },
            }
        )
    return {
        "approved": True,
        "audit_only": True,
        "action": "plan_approved_for_review",
        "audit_id": audit_id,
        "t": at,
        "message": body.message,
        "note": "Logged for review; no action was sent.",
    }
