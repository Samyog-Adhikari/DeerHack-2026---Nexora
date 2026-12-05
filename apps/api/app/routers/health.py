"""Health and status endpoints.

Registered before the root static mount so it cannot swallow these paths.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(tags=["system"])


@router.get("/health")
def health(request: Request) -> dict[str, object]:
    settings = request.app.state.settings
    return {"status": "ok", "app": settings.app_name, "version": settings.version}


@router.get("/api/v1/status")
async def status(request: Request) -> dict[str, object]:
    settings = request.app.state.settings
    store = request.app.state.store
    runtime = request.app.state.runtime
    live = await runtime.status_payload()
    tables = store.counts()

    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.version,
        "api_prefix": settings.api_prefix,
        "persistence": {
            "backend": "sqlite3 (stdlib)",
            "mode": "initialized",
            "in_memory": False,
            "database_path": str(settings.database_path),
            "tables": tables,
            "last_reading_at": store.last_reading_at(),
        },
        "streaming": {
            "endpoint": f"{settings.api_prefix}/ws",
            "mode": "initialized",
            "subscribers": live["simulator"]["subscribers"],
            "state_hz": 1.0,
            "frame_hz": 5.0,
        },
        "simulator": live["simulator"],
        "data_sources": live["data_sources"],
        "integrity": live["integrity"],
        "zones_measured": live["zones_measured"],
        "static_frontend": {
            "path": str(settings.static_dir),
            "present": settings.static_dir.is_dir(),
        },
        "device_token_configured": settings.device_token is not None,
        "provenance_note": (
            "Simulator values are SIMULATED. Hardware values are MEASURED only after an "
            "authenticated packet; no physical counter is connected in this build. "
            "Configured thresholds and capacities are ASSUMPTIONs, not safety limits."
        ),
    }
