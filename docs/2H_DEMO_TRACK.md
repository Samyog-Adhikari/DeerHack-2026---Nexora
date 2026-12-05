# SAJAK — Two-Hour Demo Track Status

This document records the verified implementation status of the **two-hour demo track**. It is a scoped demo milestone and does **not** claim completion of the full `PRD.md`, full `TASK.md` (193 tasks), Supabase/RLS, production authentication, physical hardware, or real-world crowd validation.

## Completed (Verified)

| Area | Implemented & Verified | Evidence |
|---|---|---|
| **Engine** | Pure Python flow, conservation, Greenshields speed, queue model, indicators I1–I4, attention hysteresis (`20 s` clear), set `A`/`U`, deterministic staffing (`ceil`), and cloned-state plan evaluation | `apps/api/app/engine/*.py`, `tests/engine/*.py` |
| **Runtime & Scenarios** | `VenueRuntime` 10 Hz loop with `S1` balanced, `S2` entry surge, `S3` slow exit, `S5` registration queue; WebSocket `/api/v1/ws` (`hello`, `state`, `frame`, `event`, `pong`) | `apps/api/app/sim/runtime.py`, `scenarios.py` |
| **SQLite Persistence** | Stdlib `sqlite3` store (`events`, `readings`, `device_sequences`, `zone_snapshots`, `audit_log`) | `apps/api/app/store/sqlite.py`, `tests/test_store.py` |
| **Plan Workflow** | `POST /api/v1/plan/evaluate` (cloned snapshot, Exit A/B split, staff override, throughput cap, set diffs) and `POST /api/v1/plan/approve` (audit-only `plan_approved_for_review`) | `apps/api/app/routers/plan.py`, `tests/test_api_plan.py` |
| **Analytics & Exports** | `GET /api/v1/analytics/latest` and `/{event_id}`, CSV export (`/readings.csv`), printable HTML report (`/report.html`) with legend & limits box; never fabricates missing readings | `apps/api/app/analytics/service.py`, `tests/test_api_analytics.py` |
| **Offline Replay** | Deterministic `replay/s2-entry-surge.json` (60 frames, `seed=42`), `GET /api/v1/replay`, `POST /api/v1/replay/load`, `POST /api/v1/replay/control` (`play`, `pause`, `reset`, `step`, `exit`), `REPLAY / SIMULATED` labels | `apps/api/app/sim/replay.py`, `tests/test_api_replay.py` |
| **Minimal Phone Join** | Static `/join/` page + `POST /api/v1/join`, heartbeat, leave, and TTL expiry/cleanup; explicit consent required; manual zone only (no GPS, motion, or PII); shown as `SIMULATED` | `apps/web/public/join/index.html`, `routers/join.py`, `tests/test_api_join.py` |
| **Hardware Ingest API** | `POST /api/v1/hw/reading` with `X-Device-Token` auth, duplicate `(device_id, sequence_id)` rejection (`409`), `MEASURED` provenance, fault → set `U` | `apps/api/app/routers/hw.py`, `tests/test_hw.py` |
| **Static Dashboard** | `apps/web/public` served at `/` by FastAPI: live 2D SVG radar, queue intelligence, staff planner, baseline-vs-plan comparison, replay controls, event timeline, export links | `apps/web/public/index.html`, `app.js`, `styles.css` |
| **Startup Script** | `start-sajak.ps1` verified on Windows (`pip` + `uv` fallback) serving `/`, `/join/`, `/health`, `/docs`, `/api/v1/*` | `start-sajak.ps1` |

## Partial

- **WebSocket stale/disconnect UI handling:** `apps/web/public/app.js` reconnects every `2000 ms` on socket close, but does not yet render a dedicated stale-connection banner when the backend is unreachable.
- **Next.js app (`apps/web/app`):** Placeholder route directories exist, while the active two-hour demo UI is the static frontend in `apps/web/public/`.

## Deferred (Out of Two-Hour Scope)

- Supabase project, Postgres migrations, RLS policies, and JWT/role authentication (`owner`/`operator`/`viewer`).
- Physical NodeMCU/IR doorway hardware firmware and venue lighting calibration trials.
- On-device GPS `watchPosition` / point-in-polygon geofencing.
- Optional AI/ML forecasting or advisory summaries (Phase H).
- Full `TASK.md` (193 tasks) production hardening, CI/CD, and Playwright E2E suite.
