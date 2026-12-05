"""Minimal anonymous phone-join endpoints (manual zone selection, explicit consent)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.schemas.participant import HeartbeatIn, ParticipantIn

router = APIRouter(tags=["join"])


@router.post("/api/v1/join", status_code=201)
async def join_venue(body: ParticipantIn, request: Request) -> dict:
    if not body.consent:
        raise HTTPException(
            status_code=422,
            detail="explicit consent is required before joining",
        )
    if body.mode != "manual":
        raise HTTPException(
            status_code=422,
            detail=(
                "only manual zone selection is supported in this two-hour build; GPS is disabled"
            ),
        )

    venue = request.app.state.venue
    zone_id = body.zone_id or "ENT"
    if zone_id not in {z.zone_id for z in venue.zones}:
        raise HTTPException(status_code=404, detail=f"unknown zone {zone_id!r}")

    registry = request.app.state.participants
    session = registry.join(zone_id)
    runtime = request.app.state.runtime
    request.app.state.store.audit(
        t=runtime.t,
        actor="participant",
        action="participant_joined",
        venue_id=venue.venue_id,
        event_id=runtime.event_id,
        details={"participant_id": session.participant_id, "zone_id": zone_id},
    )
    return {
        **session.to_dict(),
        "ttl_s": registry.ttl_s,
        "note": (
            "Anonymous short-lived session. Displayed as SIMULATED on radar; "
            "does not measure pressure or real crowd movement."
        ),
    }


@router.post("/api/v1/join/{participant_id}/heartbeat")
async def participant_heartbeat(participant_id: str, body: HeartbeatIn, request: Request) -> dict:
    if body.mode != "manual":
        raise HTTPException(
            status_code=422,
            detail=(
                "only manual zone selection is supported in this two-hour build; GPS is disabled"
            ),
        )
    venue = request.app.state.venue
    if body.zone_id not in {z.zone_id for z in venue.zones}:
        raise HTTPException(status_code=404, detail=f"unknown zone {body.zone_id!r}")

    session = request.app.state.participants.heartbeat(participant_id, body.zone_id)
    if session is None:
        raise HTTPException(status_code=404, detail="participant session expired or not found")
    return session.to_dict()


@router.delete("/api/v1/join/{participant_id}")
async def leave_venue(participant_id: str, request: Request) -> dict:
    removed = request.app.state.participants.leave(participant_id)
    if not removed:
        raise HTTPException(status_code=404, detail="participant session expired or not found")
    return {"removed": True, "participant_id": participant_id}


@router.get("/api/v1/participants")
async def list_participants(request: Request) -> dict:
    sessions = request.app.state.participants.list_active()
    return {
        "count": len(sessions),
        "provenance": "SIMULATED",
        "participants": [s.to_dict() for s in sessions],
    }
