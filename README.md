# SAJAK — Smart Venue and Crowd-Flow Intelligence Platform

SAJAK models a venue as connected zones and shows, in a live 2D radar, where people
are accumulating, how fast that is changing, and which door, desk or exit will struggle
next. Every displayed value is labelled **MEASURED**, **ESTIMATED** or **SIMULATED**,
with its age. SAJAK explains; trained humans decide.

## Status

- **Phase 0 (foundations):** monorepo skeleton, required docs, git hygiene, web app shell.
- **Frontend (Phases D/E/G UI):** radar, queue, scenarios, planner, analytics/report,
  admin and phone-join screens implemented against the TRD message shapes.
- The live stream in this build is produced by the in-browser deterministic simulator
  (`apps/web/lib/sim`), labelled SIMULATED throughout. It is the same scene model the
  FastAPI engine will publish, so the UI can be pointed at the real stream later.

## Run

```bash
pnpm install
pnpm dev          # http://127.0.0.1:3000
```

Login is in demo mode: open `/login`, press **Enter demo workspace**, then pick the
demo venue.

## Run the API (FastAPI)

On Windows, from the repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start-sajak.ps1
```

The script creates `apps/api/.venv` only if it is missing, installs
`apps/api/requirements.txt` only when it changed, and never touches your
environment files. It serves the API and the static site on
<http://127.0.0.1:8000/>.

Manual equivalent (any shell, after creating the virtual environment):

```bash
python -m venv apps/api/.venv
apps/api/.venv/Scripts/python.exe -m pip install -r apps/api/requirements.txt
apps/api/.venv/Scripts/python.exe -m uvicorn app.main:app \
  --app-dir apps/api --host 127.0.0.1 --port 8000
```

Endpoints: `GET /` (static site), `GET /health`, `GET /api/v1/status`,
`WS /api/v1/ws` (transport placeholder: no live runtime is connected yet).
`GET /api/v1/status` reports persistence as `not_initialized` because no store
is wired up yet; nothing is pretended to be ready.

## Documents

`docs/PRD.md`, `docs/TRD.md`, `docs/ARCHITECTURE.md`, `docs/DIRECTORY_STRUCTURE.md`,
`docs/TASK.md` (build plan and progress).

## What SAJAK never does

It does not detect stampedes, measure crowd pressure, tell real people where to run,
open gates or certify a route. Approve writes an audit record and nothing else.
