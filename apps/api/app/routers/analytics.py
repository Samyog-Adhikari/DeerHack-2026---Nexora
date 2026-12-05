"""Event analytics, CSV reading export, and printable HTML report endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import HTMLResponse

from app.analytics.service import analytics_to_html, compute_event_analytics, readings_to_csv

router = APIRouter(tags=["analytics"])


def _resolve_event(request: Request, event_id: str | None) -> dict:
    store = request.app.state.store
    event = store.latest_event() if event_id is None else store.get_event(event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="event not found")
    return event


@router.get("/api/v1/analytics/latest")
async def analytics_latest(request: Request) -> dict:
    event = _resolve_event(request, None)
    store = request.app.state.store
    return compute_event_analytics(
        event=event,
        venue=request.app.state.venue,
        readings=store.list_readings_for_event(event["id"]),
        snapshots=store.list_snapshots_for_event(event["id"]),
    )


@router.get("/api/v1/analytics/{event_id}")
async def analytics_for_event(event_id: str, request: Request) -> dict:
    event = _resolve_event(request, event_id)
    store = request.app.state.store
    return compute_event_analytics(
        event=event,
        venue=request.app.state.venue,
        readings=store.list_readings_for_event(event["id"]),
        snapshots=store.list_snapshots_for_event(event["id"]),
    )


@router.get("/api/v1/analytics/latest/readings.csv")
async def export_latest_readings_csv(request: Request) -> Response:
    event = _resolve_event(request, None)
    csv_text = readings_to_csv(request.app.state.store.list_readings_for_event(event["id"]))
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="sajak-readings-{event["id"]}.csv"'
        },
    )


@router.get("/api/v1/analytics/{event_id}/readings.csv")
async def export_event_readings_csv(event_id: str, request: Request) -> Response:
    event = _resolve_event(request, event_id)
    csv_text = readings_to_csv(request.app.state.store.list_readings_for_event(event["id"]))
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="sajak-readings-{event["id"]}.csv"'
        },
    )


@router.get("/api/v1/analytics/latest/report.html")
async def export_latest_report_html(request: Request) -> HTMLResponse:
    event = _resolve_event(request, None)
    store = request.app.state.store
    report = compute_event_analytics(
        event=event,
        venue=request.app.state.venue,
        readings=store.list_readings_for_event(event["id"]),
        snapshots=store.list_snapshots_for_event(event["id"]),
    )
    return HTMLResponse(content=analytics_to_html(report))


@router.get("/api/v1/analytics/{event_id}/report.html")
async def export_event_report_html(event_id: str, request: Request) -> HTMLResponse:
    event = _resolve_event(request, event_id)
    store = request.app.state.store
    report = compute_event_analytics(
        event=event,
        venue=request.app.state.venue,
        readings=store.list_readings_for_event(event["id"]),
        snapshots=store.list_snapshots_for_event(event["id"]),
    )
    return HTMLResponse(content=analytics_to_html(report))
