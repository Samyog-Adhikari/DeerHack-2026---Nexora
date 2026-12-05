"""Read-only venue state endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(tags=["state"])


@router.get("/api/v1/state")
async def latest_state(request: Request) -> dict:
    """Latest complete venue state, produced by the engine tick."""
    runtime = request.app.state.runtime
    async with runtime.lock:
        return runtime.state_payload()


@router.get("/api/v1/queue")
async def latest_queue(request: Request) -> dict:
    runtime = request.app.state.runtime
    async with runtime.lock:
        tick = runtime.latest
        return {
            "t": tick.t,
            "queue": [point.model_dump() for point in tick.queue],
            "simulator": runtime.describe(),
            "note": "Queue values are SIMULATED; service rates are ASSUMPTIONs.",
        }


@router.get("/api/v1/venues/demo")
async def demo_venue(request: Request) -> dict:
    return request.app.state.venue.model_dump()
