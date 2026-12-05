"""SAJAK API entry point.

Serves the JSON API, the WebSocket stream and, at the root, the static frontend
directory ``apps/web/public``. API routes are registered before the root mount so
static hosting can never swallow an API path.

Run from the repository root:

    apps/api/.venv/Scripts/python.exe -m uvicorn app.main:app \
        --app-dir apps/api --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, get_settings
from app.routers import analytics, audit, health, hw, join, plan, replay, sim, state
from app.sim.participants import ParticipantRegistry
from app.sim.runtime import VenueRuntime
from app.store.sqlite import SqliteStore
from app.stream.hub import Hub
from app.venue.loader import load_venue


def _missing_frontend_page(settings: Settings) -> HTMLResponse:
    """Shown only when no static frontend directory exists."""
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{settings.app_name}</title>
</head>
<body style="font:16px/1.6 system-ui;background:#0b0f14;color:#e6edf3;padding:3rem">
<main style="max-width:42rem;margin:0 auto">
  <h1>SAJAK API</h1>
  <p>No static frontend directory at <code>{settings.static_dir}</code>.</p>
  <p>API: <a href="/health">/health</a>, <a href="/api/v1/status">/api/v1/status</a>.</p>
  <p>Simulated values are SIMULATED; thresholds are ASSUMPTIONs, not safety limits.</p>
</main>
</body>
</html>
"""
    return HTMLResponse(page)


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or get_settings()
    store = SqliteStore(config.database_path)
    event_id = store.seed_demo_event()
    venue = load_venue()
    hub = Hub()
    participants = ParticipantRegistry()
    runtime = VenueRuntime(venue, store, hub, event_id=event_id, participants=participants)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        await runtime.start()
        try:
            yield
        finally:
            await runtime.stop()

    app = FastAPI(title=config.app_name, version=config.version, lifespan=lifespan)
    app.state.settings = config
    app.state.store = store
    app.state.venue = venue
    app.state.hub = hub
    app.state.participants = participants
    app.state.runtime = runtime
    app.state.event_id = event_id

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(config.allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    # API routes first: the root StaticFiles mount added below matches everything.
    app.include_router(health.router)
    app.include_router(state.router)
    app.include_router(sim.router)
    app.include_router(plan.router)
    app.include_router(analytics.router)
    app.include_router(replay.router)
    app.include_router(join.router)
    app.include_router(audit.router)
    app.include_router(hw.router)

    @app.websocket(f"{config.api_prefix}/ws")
    async def stream(socket: WebSocket) -> None:
        await socket.accept()
        try:
            # Send the handshake and first snapshot before joining the hub, so a
            # broadcast cannot land between them and reorder the first messages.
            await socket.send_json(
                {
                    "type": "hello",
                    "stream": "initialized",
                    "event_id": runtime.event_id,
                    "venue_id": venue.venue_id,
                    "t": runtime.t,
                    "provenance": "SIMULATED",
                }
            )
            await socket.send_json({"type": "state", **runtime.state_payload()})
            hub.add(socket)
            while True:
                raw = await socket.receive_text()
                try:
                    message = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(message, dict) and message.get("type") == "ping":
                    await socket.send_json({"type": "pong"})
        except WebSocketDisconnect:
            return
        finally:
            hub.remove(socket)

    static_dir: Path = config.static_dir
    if static_dir.is_dir():
        app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")
    else:

        @app.get("/", include_in_schema=False)
        def missing_frontend() -> HTMLResponse:
            return _missing_frontend_page(config)

    return app


app = create_app()
