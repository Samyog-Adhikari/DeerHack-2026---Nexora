"""Hardware ingest contract (Appendix A.1 doorway packet).

This is only the receiving API. No firmware and no physical calibration exists.
The server stamps `received_at` and `MEASURED`; the device clock is never trusted.
"""

from __future__ import annotations

import secrets
import time

from fastapi import APIRouter, HTTPException, Request

from app.schemas.reading import ReadingIn

router = APIRouter(tags=["hardware"])


@router.post("/api/v1/hw/reading", status_code=202)
async def ingest_reading(reading: ReadingIn, request: Request) -> dict:
    settings = request.app.state.settings
    store = request.app.state.store
    runtime = request.app.state.runtime
    venue = request.app.state.venue

    if not settings.device_token:
        raise HTTPException(
            status_code=503,
            detail=(
                "hardware ingest disabled: SAJAK_DEVICE_TOKEN is not configured, so no "
                "measurement can be authenticated"
            ),
        )

    token = request.headers.get("x-device-token")
    if token is None or not secrets.compare_digest(token, settings.device_token):
        raise HTTPException(status_code=401, detail="invalid or missing X-Device-Token")

    if reading.door_id not in {conn.conn_id for conn in venue.connections}:
        raise HTTPException(status_code=422, detail=f"unknown door_id {reading.door_id!r}")

    received_at = time.time()
    reading_id, duplicate = store.record_reading(
        event_id=runtime.event_id,
        received_at=received_at,
        device_id=reading.device_id,
        sequence_id=reading.sequence_id,
        door_id=reading.door_id,
        count_in=reading.count_in,
        count_out=reading.count_out,
        interval_ms=reading.interval_ms,
        sensor_ok=reading.sensor_ok,
        uptime_s=reading.uptime_s,
        provenance="MEASURED",
    )
    if duplicate:
        raise HTTPException(
            status_code=409,
            detail={
                "error": "duplicate packet",
                "device_id": reading.device_id,
                "sequence_id": reading.sequence_id,
            },
        )

    async with runtime.lock:
        state = runtime.state
        conn = venue.connection(reading.door_id)
        state.set_zone_source(conn.to_zone, f"hardware:{reading.device_id}")
        state.mark_fault(reading.door_id, not reading.sensor_ok, now=state.t)
        if reading.count_in:
            state.record_crossing(
                reading.door_id, reading.count_in, now=state.t, provenance="MEASURED"
            )
        if reading.count_out:
            state.record_reverse_crossing(
                reading.door_id, reading.count_out, now=state.t, provenance="MEASURED"
            )
    await runtime.publish()

    return {
        "accepted": True,
        "reading_id": reading_id,
        "received_at": received_at,
        "provenance": "MEASURED",
        "sensor_ok": reading.sensor_ok,
        "duplicate": False,
        "note": "Server-assigned time and provenance; the device clock is ignored.",
    }
