"""Event analytics, CSV export, and printable HTML report over persisted store data."""

from __future__ import annotations

import csv
import html
import io
from collections import defaultdict

from app.schemas.venue import Venue

LIMITS_TEXT = (
    "Prototype; values may be SIMULATED/ESTIMATED; "
    "assumptions are configurable; not a certified safety product."
)


def _provenance_summary(values: list[str]) -> str:
    unique = {v for v in values if v}
    if not unique:
        return "NONE"
    if len(unique) == 1:
        return next(iter(unique))
    if "SIMULATED" in unique:
        return "SIMULATED"
    if "ESTIMATED" in unique:
        return "ESTIMATED"
    return "MEASURED"


def compute_event_analytics(
    *,
    event: dict,
    venue: Venue,
    readings: list[dict],
    snapshots: list[dict],
) -> dict:
    """Compute post-event analytics strictly from persisted readings and snapshots."""
    entry_doors = {
        conn.conn_id for conn in venue.connections if venue.zone(conn.from_zone).kind == "source"
    }
    exit_doors = {
        conn.conn_id for conn in venue.connections if venue.zone(conn.to_zone).kind == "exit"
    }
    queue_zones = {
        zone.zone_id for zone in venue.zones if zone.kind in {"queue", "waiting"}
    }

    # 1. Attendance (entries minus exits) from persisted doorway readings
    if readings:
        entries = sum(int(r["count_in"]) for r in readings if r["door_id"] in entry_doors)
        exits = sum(
            int(r["count_in"]) + int(r["count_out"])
            for r in readings
            if r["door_id"] in exit_doors
        ) + sum(int(r["count_out"]) for r in readings if r["door_id"] in entry_doors)
        attendance_val: int | None = entries - exits
        att_prov = _provenance_summary([str(r["provenance"]) for r in readings])
        attendance = {
            "value": attendance_val,
            "entries": entries,
            "exits": exits,
            "readings_count": len(readings),
            "provenance": att_prov,
            "assumption": (
                "ASSUMPTION — attendance = sum(entry door count_in) - sum(exit crossings) "
                "across persisted doorway readings."
            ),
        }
    else:
        attendance = {
            "value": None,
            "entries": None,
            "exits": None,
            "readings_count": 0,
            "provenance": "NONE",
            "assumption": (
                "ASSUMPTION — no doorway readings persisted; "
                "missing measurements are not fabricated."
            ),
        }

    # 2. Peak 5-minute arrival window (or actual shorter session window)
    entry_readings = [r for r in readings if r["door_id"] in entry_doors]
    if entry_readings:
        times = [float(r["received_at"]) for r in entry_readings]
        span_s = max(times) - min(times)
        shorter_than_5m = span_s < 300.0
        window_s = max(0.0, span_s) if shorter_than_5m else 300.0
        peak_arrivals = 0
        if shorter_than_5m:
            peak_arrivals = sum(int(r["count_in"]) for r in entry_readings)
        else:
            left = 0
            running = 0
            for right, row in enumerate(entry_readings):
                running += int(row["count_in"])
                while float(entry_readings[right]["received_at"]) - float(
                    entry_readings[left]["received_at"]
                ) > 300.0:
                    running -= int(entry_readings[left]["count_in"])
                    left += 1
                if running > peak_arrivals:
                    peak_arrivals = running
        peak_arrival_window = {
            "value": peak_arrivals,
            "window_s": round(window_s, 1),
            "is_shorter_than_5_min": shorter_than_5m,
            "window_label": (
                f"actual session window ({round(window_s, 1)} s, shorter than 5 min)"
                if shorter_than_5m
                else "5-minute sliding window (300 s)"
            ),
            "provenance": _provenance_summary([str(r["provenance"]) for r in entry_readings]),
            "assumption": (
                "ASSUMPTION — peak arrivals computed over 300 s window, or the full recording "
                "span when shorter than 5 minutes."
            ),
        }
    else:
        peak_arrival_window = {
            "value": None,
            "window_s": None,
            "is_shorter_than_5_min": None,
            "window_label": "no entry readings recorded",
            "provenance": "NONE",
            "assumption": (
                "ASSUMPTION — no entry readings persisted; missing measurements are not fabricated."
            ),
        }

    # 3. Per-zone average & peak occupancy + time in attention set from zone_snapshots
    by_zone: dict[str, list[dict]] = defaultdict(list)
    for snap in snapshots:
        by_zone[str(snap["zone_id"])].append(snap)

    zones_out: list[dict] = []
    total_attention_s = 0.0
    for zone in venue.zones:
        z_snaps = sorted(by_zone.get(zone.zone_id, []), key=lambda s: float(s["t"]))
        if not z_snaps:
            zones_out.append(
                {
                    "zone_id": zone.zone_id,
                    "name": zone.name,
                    "samples": 0,
                    "avg_occupancy": None,
                    "peak_occupancy": None,
                    "avg_density": None,
                    "peak_density": None,
                    "time_in_attention_s": 0.0,
                    "provenance": "NONE",
                    "assumption": venue.assumptions.get(
                        f"{zone.zone_id}.area_m2",
                        "ASSUMPTION — schematic zone area and snapshot interval",
                    ),
                }
            )
            continue

        occs = [int(s["occupancy"]) for s in z_snaps]
        dens = [float(s["density"]) for s in z_snaps]
        att_s = 0.0
        for i in range(len(z_snaps) - 1):
            if int(z_snaps[i]["in_attention"]):
                att_s += max(0.0, float(z_snaps[i + 1]["t"]) - float(z_snaps[i]["t"]))
        total_attention_s += att_s
        zones_out.append(
            {
                "zone_id": zone.zone_id,
                "name": zone.name,
                "samples": len(z_snaps),
                "avg_occupancy": round(sum(occs) / len(occs), 2),
                "peak_occupancy": max(occs),
                "avg_density": round(sum(dens) / len(dens), 4),
                "peak_density": round(max(dens), 4),
                "time_in_attention_s": round(att_s, 2),
                "provenance": _provenance_summary([str(s["provenance"]) for s in z_snaps]),
                "assumption": venue.assumptions.get(
                    f"{zone.zone_id}.area_m2",
                    "ASSUMPTION — schematic zone area and snapshot interval",
                ),
            }
        )

    # 4. Peak queue & queue trend from queue/waiting zone snapshots
    queue_snaps = sorted(
        (s for s in snapshots if str(s["zone_id"]) in queue_zones),
        key=lambda s: float(s["t"]),
    )
    if queue_snaps:
        q_occs = [int(s["occupancy"]) for s in queue_snaps]
        peak_queue_val: int | None = max(q_occs)
        if len(q_occs) < 2:
            trend = "insufficient_data"
        else:
            mid = len(q_occs) // 2
            first_avg = sum(q_occs[:mid]) / max(1, mid)
            second_avg = sum(q_occs[mid:]) / max(1, len(q_occs) - mid)
            if second_avg - first_avg > 0.5:
                trend = "rising"
            elif first_avg - second_avg > 0.5:
                trend = "falling"
            else:
                trend = "steady"
        q_prov = _provenance_summary([str(s["provenance"]) for s in queue_snaps])
    else:
        peak_queue_val = None
        trend = "no_data"
        q_prov = "NONE"

    queue_summary = {
        "peak_queue": peak_queue_val,
        "trend": trend,
        "samples": len(queue_snaps),
        "provenance": q_prov,
        "assumption": (
            "ASSUMPTION — queue trend compares first-half vs second-half mean occupancy "
            "across persisted queue-zone snapshots."
        ),
    }

    attention_summary = {
        "total_zone_attention_s": round(total_attention_s, 2),
        "provenance": _provenance_summary([str(s["provenance"]) for s in snapshots]),
        "assumption": (
            "ASSUMPTION — time in attention set integrates intervals between consecutive "
            "persisted snapshots where in_attention=1."
        ),
    }

    return {
        "event": event,
        "limits": LIMITS_TEXT,
        "provenance_legend": {
            "MEASURED": "Authenticated hardware reading stored by the server.",
            "ESTIMATED": "Derived from opted-in phone zone reports or rate ratios.",
            "SIMULATED": "Generated by the deterministic demo simulator or replay.",
            "ASSUMPTION": "Configured threshold, area, or throughput parameter—not a safety limit.",
        },
        "attendance": attendance,
        "peak_arrival_window": peak_arrival_window,
        "queue": queue_summary,
        "attention": attention_summary,
        "zones": zones_out,
    }


def readings_to_csv(readings: list[dict]) -> str:
    """Serialize persisted readings to CSV without fabricating rows."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "event_id",
            "received_at",
            "device_id",
            "sequence_id",
            "door_id",
            "count_in",
            "count_out",
            "interval_ms",
            "sensor_ok",
            "uptime_s",
            "provenance",
        ]
    )
    for row in readings:
        writer.writerow(
            [
                row["id"],
                row["event_id"],
                row["received_at"],
                row["device_id"],
                row["sequence_id"],
                row["door_id"],
                row["count_in"],
                row["count_out"],
                row["interval_ms"],
                row["sensor_ok"],
                row["uptime_s"],
                row["provenance"],
            ]
        )
    return buf.getvalue()


def analytics_to_html(report: dict) -> str:
    """Render a one-click printable HTML report from the computed analytics dict."""
    ev = report["event"]
    att = report["attendance"]
    peak = report["peak_arrival_window"]
    q = report["queue"]

    att_text = (
        f"{att['value']} (entries: {att['entries']}, exits: {att['exits']})"
        if att["value"] is not None
        else "No doorway readings recorded"
    )
    peak_text = (
        f"{peak['value']} arrivals ({peak['window_label']})"
        if peak["value"] is not None
        else "No entry readings recorded"
    )
    peak_q_text = f"{q['peak_queue']} people" if q["peak_queue"] is not None else "No snapshots"

    zone_rows = "\n".join(
        f"<tr>"
        f"<td>{html.escape(str(z['zone_id']))} — {html.escape(str(z['name']))}</td>"
        f"<td>{z['samples']}</td>"
        f"<td>{z['avg_occupancy'] if z['avg_occupancy'] is not None else '—'}</td>"
        f"<td>{z['peak_occupancy'] if z['peak_occupancy'] is not None else '—'}</td>"
        f"<td>{z['time_in_attention_s']} s</td>"
        f"<td><span class='tag'>{html.escape(str(z['provenance']))}</span></td>"
        f"</tr>"
        for z in report["zones"]
    )
    legend_rows = "\n".join(
        f"<li><strong>{html.escape(k)}:</strong> {html.escape(v)}</li>"
        for k, v in report["provenance_legend"].items()
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>SAJAK Event Report — {html.escape(str(ev['id']))}</title>
<style>
  body {{
    font: 14px/1.5 system-ui, sans-serif; color: #16202a;
    max-width: 920px; margin: 24px auto; padding: 0 16px;
  }}
  h1, h2 {{ margin: 0 0 8px; }}
  .meta {{ color: #526373; font-size: 13px; margin-bottom: 16px; }}
  .limits {{
    border: 2px solid #b45309; background: #fffbeb; color: #78350f;
    padding: 12px 14px; border-radius: 6px; margin-bottom: 18px; font-weight: 600;
  }}
  .legend {{
    border: 1px solid #cbd5e1; background: #f8fafc;
    padding: 12px 14px; border-radius: 6px; margin-bottom: 18px;
  }}
  .legend ul {{ margin: 6px 0 0; padding-left: 18px; }}
  .grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 12px; margin-bottom: 18px;
  }}
  .card {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 12px; }}
  .card small {{ display: block; color: #64748b; text-transform: uppercase; font-size: 11px; }}
  .card strong {{ display: block; font-size: 18px; margin: 4px 0; }}
  .tag {{
    display: inline-block; font-size: 11px; font-weight: 700; padding: 2px 6px;
    border: 1px solid #94a3b8; border-radius: 4px; background: #f1f5f9;
  }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 8px; }}
  th, td {{ text-align: left; padding: 8px; border-bottom: 1px solid #e2e8f0; }}
  th {{ font-size: 12px; text-transform: uppercase; color: #475569; }}
  .actions {{ margin-bottom: 16px; }}
  button {{
    padding: 8px 14px; border: 1px solid #1e293b; background: #1e293b;
    color: #fff; border-radius: 6px; cursor: pointer;
  }}
  @media print {{ .actions {{ display: none; }} body {{ margin: 0; }} }}
</style>
</head>
<body>
  <div class="actions"><button onclick="window.print()">Print / Save PDF</button></div>
  <h1>SAJAK Event Analytics Report</h1>
  <div class="meta">
    Event: <strong>{html.escape(str(ev['name']))}</strong>
    (<code>{html.escape(str(ev['id']))}</code>)
    · Mode: {html.escape(str(ev['mode']))}
    · Scenario: {html.escape(str(ev.get('scenario') or '—'))}
  </div>
  <div class="limits" role="note">LIMITS: {html.escape(report['limits'])}</div>
  <div class="legend">
    <strong>Provenance &amp; Assumption Legend</strong>
    <ul>{legend_rows}</ul>
  </div>
  <div class="grid">
    <div class="card">
      <small>Attendance (entries - exits)</small>
      <strong>{html.escape(att_text)}</strong>
      <span class="tag">{html.escape(str(att['provenance']))}</span>
    </div>
    <div class="card">
      <small>Peak arrival window</small>
      <strong>{html.escape(peak_text)}</strong>
      <span class="tag">{html.escape(str(peak['provenance']))}</span>
    </div>
    <div class="card">
      <small>Peak queue &amp; trend</small>
      <strong>{html.escape(peak_q_text)} · {html.escape(str(q['trend']))}</strong>
      <span class="tag">{html.escape(str(q['provenance']))}</span>
    </div>
  </div>
  <h2>Zone Summary</h2>
  <table>
    <thead>
      <tr>
        <th>Zone</th><th>Samples</th><th>Avg occ.</th>
        <th>Peak occ.</th><th>Time in attention</th><th>Provenance</th>
      </tr>
    </thead>
    <tbody>{zone_rows}</tbody>
  </table>
</body>
</html>
"""
