"""Offline replay endpoints (REPLAY / SIMULATED)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.sim.replay import list_replays

router = APIRouter(tags=["replay"])


class ReplayLoadIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    replay_id: str = Field(default="s2-entry-surge", min_length=1, max_length=64)


class ReplayControlIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["play", "pause", "reset", "step", "exit"]


@router.get("/api/v1/replay")
async def replay_status(request: Request) -> dict:
    runtime = request.app.state.runtime
    async with runtime.lock:
        current = runtime.replay.describe() if runtime.replay is not None else {"active": False}
    return {
        "label": "REPLAY / SIMULATED",
        "replays": list_replays(),
        "current": current,
    }


@router.post("/api/v1/replay/load")
async def replay_load(body: ReplayLoadIn, request: Request) -> dict:
    try:
        return await request.app.state.runtime.load_replay(body.replay_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/api/v1/replay/control")
async def replay_control(body: ReplayControlIn, request: Request) -> dict:
    try:
        return await request.app.state.runtime.control_replay(body.action)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
