"""Simulator control endpoints. They only call the runtime, never the maths."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.schemas.api import ApproveIn, CapacityIn, ControlIn, ScenarioIn, StaffIn

router = APIRouter(tags=["simulator"])


@router.post("/api/v1/sim/scenario")
async def choose_scenario(body: ScenarioIn, request: Request) -> dict:
    return await request.app.state.runtime.set_scenario(body.scenario)


@router.post("/api/v1/sim/control")
async def control(body: ControlIn, request: Request) -> dict:
    if body.action == "speed" and body.speed is None:
        raise HTTPException(status_code=422, detail="speed is required for action 'speed'")
    return await request.app.state.runtime.control(body.action, body.speed)


@router.post("/api/v1/sim/capacity")
async def capacity(body: CapacityIn, request: Request) -> dict:
    venue = request.app.state.venue
    known = {conn.conn_id for conn in venue.connections}
    if body.conn_id not in known:
        raise HTTPException(status_code=404, detail=f"unknown connection {body.conn_id!r}")
    return await request.app.state.runtime.set_capacity(body.conn_id, body.capacity_pps)


@router.post("/api/v1/sim/staff")
async def staff(body: StaffIn, request: Request) -> dict:
    venue = request.app.state.venue
    service_points = {conn.conn_id for conn in venue.service_points()}
    if body.conn_id not in service_points:
        raise HTTPException(status_code=404, detail=f"unknown service point {body.conn_id!r}")
    return await request.app.state.runtime.set_staff(body.conn_id, body.staff)


@router.post("/api/v1/plans/approve")
async def approve(body: ApproveIn, request: Request) -> dict:
    """Approval is an audit record. It changes no other table and sends nothing."""
    runtime = request.app.state.runtime
    store = request.app.state.store
    async with runtime.lock:
        at = runtime.t
        store.audit(
            t=at,
            actor="operator",
            action="plan_approved_for_review",
            venue_id=runtime.venue.venue_id,
            event_id=runtime.event_id,
            details={"message": body.message},
        )
        await request.app.state.hub.broadcast(
            {
                "type": "event",
                "event": {
                    "t": at,
                    "kind": "plan_approved_for_review",
                    "message": body.message,
                    "details": {"audit_only": True},
                },
            }
        )
    return {"approved": True, "audit_only": True, "t": at}
