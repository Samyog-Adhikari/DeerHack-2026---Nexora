"""Audit timeline endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Query, Request

router = APIRouter(tags=["audit"])


@router.get("/api/v1/audit")
async def audit_timeline(request: Request, limit: int = Query(default=50, ge=1, le=500)) -> dict:
    return {"entries": request.app.state.store.list_audit(limit=limit)}
