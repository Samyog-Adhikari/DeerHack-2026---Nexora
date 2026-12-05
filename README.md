# SAJAK — Smart Venue and Crowd-Flow Intelligence Platform

SAJAK models a venue as connected zones and shows, in a live 2D radar, where people
are accumulating, how fast that is changing, and which door, desk or exit may need
attention next. Every displayed value is labelled **MEASURED**, **ESTIMATED**,
**SIMULATED**, or **ASSUMPTION**, with its age. SAJAK explains; trained humans decide.

## Quick Start (Windows Two-Hour Demo Track)

From the repository root in PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start-sajak.ps1
```

This creates `apps/api/.venv` if missing, installs `apps/api/requirements.txt` when
needed, and starts FastAPI + the static dashboard on **http://127.0.0.1:8000/**.

### Manual Setup & Run

```powershell
python -m venv apps/api/.venv
apps/api/.venv/Scripts/python.exe -m pip install -r apps/api/requirements.txt
apps/api/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir apps/api --host 127.0.0.1 --port 8000
```

## URLs

- **Operator Dashboard:** `http://127.0.0.1:8000/`
- **Phone Join (anonymous manual zone):** `http://127.0.0.1:8000/join/`
- **Interactive API Docs (Swagger UI):** `http://127.0.0.1:8000/docs`
- **Health & Status:** `http://127.0.0.1:8000/health`, `http://127.0.0.1:8000/api/v1/status`
- **Live State & Stream:** `GET /api/v1/state`, `WS /api/v1/ws`
- **Plan Evaluation & Audit-Only Approval:** `POST /api/v1/plan/evaluate`, `POST /api/v1/plan/approve`
- **Analytics & Exports:** `GET /api/v1/analytics/latest`, `GET /api/v1/analytics/latest/readings.csv`, `GET /api/v1/analytics/latest/report.html`
- **Offline Replay:** `GET /api/v1/replay`, `POST /api/v1/replay/load`, `POST /api/v1/replay/control`

## Environment Variables

All variables are optional and have safe local defaults in `apps/api/app/config.py`:

| Variable | Default | Purpose |
|---|---|---|
| `SAJAK_APP_NAME` | `SAJAK API` | FastAPI application title |
| `SAJAK_DB_PATH` | `apps/api/var/sajak.db` | Local SQLite database path |
| `SAJAK_ALLOWED_ORIGINS` | Loopback `:3000` and `:8000` | Comma-separated CORS origins |
| `SAJAK_DEVICE_TOKEN` | Unset (disabled) | Required `X-Device-Token` for `POST /api/v1/hw/reading` |
| `SAJAK_STATIC_DIR` | `apps/web/public` | Static dashboard directory served at `/` |

## Running Tests

```powershell
cd apps/api
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check app tests
```

## Troubleshooting

- **Port 8000 already in use:** Run `.\start-sajak.ps1 -Port 8010` to use another port.
- **Virtual environment missing `pip` (created by `uv`):** `start-sajak.ps1` automatically falls back to `python -m uv pip install`.
- **Hardware ingest returns `503`:** `SAJAK_DEVICE_TOKEN` is unset by default; set it in your shell before testing `POST /api/v1/hw/reading`.

## What SAJAK Never Does

SAJAK does not detect stampedes, measure crowd pressure, track cameras/biometrics,
tell real people where to move, open gates, or certify a route as safe.
"Approve for review" writes a single `audit_log` row and performs no operational action.
