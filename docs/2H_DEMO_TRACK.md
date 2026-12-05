# SAJAK — Two-Hour Demo Track

**Status:** planning only. No feature code has been written against this document yet.
**Author:** lead engineer, 5 December 2026.
**Audience:** whoever runs the next two hours of work and whoever demos it.
**Relationship to the rest of the docs:** this is a **demo-scope exception**. It does not
complete, replace or supersede `PRD.md`, `TRD.md`, `ARCHITECTURE.md` or `TASK.md`. Where this
document is narrower than the PRD/TRD, the PRD/TRD still define "done" for the product.

---

## 0. Read this first: three premises in the brief were wrong

The brief described the repository as it was expected to be, not as it is. Verified against the
working tree on branch `master` at commit `5c95fde`:

| Assumed | Verified reality |
|---------|------------------|
| `apps/web/public/index.html`, `app.js`, `styles.css` is the only substantial app | **No `apps/web/public` directory exists.** There is no vanilla HTML/CSS/JS application anywhere in the repo. The only implemented UI is a Next.js 15 App Router app (TypeScript, React 19, Tailwind v4) in `apps/web/app`, `apps/web/components`, `apps/web/lib`. |
| The JavaScript simulation is local/browser-only | True, but it is **TypeScript** (`apps/web/lib/sim/*.ts`, 877 lines) driven by a zustand store (`apps/web/lib/stream/store.ts`), not browser-global JS. |
| Contracts, migrations, replay "may be placeholders" | They are **empty directories**: `packages/contracts/` (0 files), `supabase/migrations/` (0 files), `replay/` (0 files). Git does not track empty directories. |
| A final implementation-plan PDF exists in the repo | **No `.pdf` file exists.** The five `.txt` files in the ignored `.cloud-attachments/` folder are PRD, TRD, TASK v2, ARCHITECTURE and DIRECTORY_STRUCTURE. There is also **no `docs/TECH_STACK.md`**, although TASK.md cites it. |
| There may be no runnable FastAPI app | Correct. `apps/api/app` contains only `config.py`, `engine/`, `schemas/`, `venue/`. There is **no `main.py`, no router, no HTTP layer, no database**. `fastapi`/`uvicorn` are declared in `pyproject.toml` and installed, but nothing serves them. |

**Consequence for the decision below.** The brief asked to keep the existing vanilla UI because
rebuilding the frontend would discard the only implemented UI. That reasoning still holds, but the
UI it protects is the **Next.js app**, which is already built, styled and verified. Writing a
vanilla HTML/CSS/JS frontend now would destroy the only implemented UI and consume the entire
budget — the exact outcome the brief wanted to avoid. So the decision below keeps the implemented
Next.js UI and swaps only the data source.

---

## 1. Verified repository status

**Branch:** `master`. **Working tree:** clean. **Commits:** 3
(`452e3a1` phases 0 + frontend, `38f472a` env examples, `5c95fde` Phase A engine).
No uncommitted user work exists, so nothing can be overwritten by accident.

### Implemented and verified

| Area | What exists | Evidence |
|------|-------------|----------|
| Engine (Phase A) | `apps/api/app/engine/`: conservation, flow/density, queue, indicators I1–I4, attention hysteresis, sets, staffing, plan evaluation, tick aggregation, event records. Pure Python, no I/O imports. | `cd apps/api && uv run pytest` → **68 passed**; `uv run ruff check app tests` → clean; `tests/engine/test_imports.py` enforces the no-I/O rule. |
| Venue model | `apps/api/app/schemas/` (venue, reading, zone state, plan, participant, events), `apps/api/app/venue/` loader + graph, `venues/demo-venue.json` with five zones, two doors, two exits, service point and waiting zone. | Venue schema and FR-V3 validation tests pass. |
| Frontend | Radar (`RadarCanvas`, Canvas 2D), zone detail sheet, attention list, door counts, queue panel, scenario controls, compare/planner panels, replay bar, analytics + report view, admin venue editor, audit view, `/login`, `/venues`, `/join/[token]` phone page, role-aware UI, provenance badges, limits line, middleware route guard. | `pnpm typecheck` and `pnpm build` pass; all routes returned 200 on a previous run. |
| In-browser twin | Deterministic `SimEngine` fed by `useLive` store: start/pause/reset/speed, S1–S3 (+ S4/S5 plans), capacity and staff changes, fault injection, 10 Hz recording buffer, seek/replay, audit record on approve. | Runs; conservation stays at Δ 0 in the UI. |

### Missing (relevant to this track)

- **No HTTP API.** No `main.py`, no `/health`, no state endpoint, no WebSocket. The UI cannot leave
  its local twin today.
- **No persistence.** No SQLite, no Supabase schema, no migrations, no seed, no session files on disk.
- **No backend simulator.** The engine is complete but nothing drives it over time in Python; the
  scenario/tick loop exists only in TypeScript.
- **No contracts.** `packages/contracts` is empty, so web types are hand-written (`apps/web/lib/types.ts`).
- **No tests for the web app** (no Vitest/Playwright config), **no CI** (`.github/workflows` exists but no
  workflow file), and Phase 0 gate items 0.4, 0.7–0.9, 0.12–0.18 remain open.
- **Nothing is running right now.** Both `127.0.0.1:3000` and `127.0.0.1:8000` are down.

### Working commands (verified on this machine)

```bash
# API engine and tests (uv 0.13.13, Python 3.14.7)
cd apps/api && uv run pytest          # 68 passed
cd apps/api && uv run ruff check app tests
cd apps/api && uv run ruff format --check app tests

# Web app (Node 24.19.0, pnpm 12.11.2)
pnpm install                          # already installed; lockfile committed
pnpm dev                              # http://127.0.0.1:3000
pnpm typecheck
pnpm build
```

There is **no** working `pnpm dev` for the API, no `uv run uvicorn`, and no database command,
because none of those exist yet.

---

## 2. Chosen two-hour architecture, and why

### Decision

**Keep the implemented Next.js UI. Add a small FastAPI + SQLite service that drives the existing
Python engine and streams frames to that UI. The in-browser twin stays as an offline fallback.**

```
apps/api  FastAPI (uvicorn)
  ├── main.py            app factory, CORS for http://127.0.0.1:3000, /api/v1 prefix
  ├── runtime.py         one asyncio task, 100 ms step, wraps engine/tick.py, scenario S1–S3
  ├── routers/state.py   GET /api/v1/health, GET /api/v1/state, GET /api/v1/venues/{id}
  ├── routers/stream.py  WS /api/v1/ws  (frame 5 Hz, state 1 Hz, event, hello)
  ├── store/sqlite.py    stdlib sqlite3: events, audit, recorded sessions
  └── (existing engine/, schemas/, venue/)

apps/web  Next.js (unchanged visually)
  └── lib/stream/client.ts   WS client with reconnect; store swaps source when API is reachable
```

### Why this and not the alternatives

| Option | Why not |
|--------|---------|
| Rebuild as vanilla HTML/CSS/JS per the PDF | The vanilla app does not exist. The PDF's stack was written for a greenfield build; here it would throw away 5,350 lines of working, styled, type-checked UI (TS/TSX/CSS across `apps/web/app`, `components`, `lib`) and the whole two hours. |
| Go straight to the full Next.js + Supabase stack from TASK.md | Supabase needs a project, schema, migrations, seed, RLS policies, `@supabase/ssr` wiring and a JWT guard — far beyond two hours, and TASK.md itself lists it as unfinished Phase 0 work. |
| Leave the in-browser twin as the demo | Zero backend work, but the brief explicitly wants the simulation connected to a backend, and a demo with no server cannot show a live stream, fault handling or audit persistence. |
| Port the TypeScript simulator to Python and keep a single implementation | Correct long-term (the PRD says one engine), but the Python engine already exists and is tested. Duplicating the twin in Python is worse than wrapping it. |

**SQLite over Supabase** because `sqlite3` is in the standard library: no install, no network, no
credentials, no RLS surface to get wrong, and the demo survives a dead Wi-Fi connection. It is
explicitly a demo store; Postgres/Supabase remains the production target.

**FastAPI over anything else** because `pyproject.toml` already declares `fastapi` and
`uvicorn[standard]`, `uv` already locks them, and the tests already import through that venv.

### Document conflict, resolved explicitly

`TASK.md` says PRD and TRD win over the PDF. The PDF (as described in the brief; the file is not in
this repo) chooses vanilla + FastAPI + SQLite and puts hardware at Priority 2 with AI optional. The
PRD/TRD choose Next.js + Supabase + PixiJS with hardware at P1 and AI at P2.

For this track the conflict is **not** settled by flipping that rule. It is settled by scope: we are
not building the product in two hours, we are making a demo of the part that already exists run
against a real backend. Inside that scope, the PRD's UI already exists and is kept; the TRD's
transport (WebSocket `frame`/`state`/`event` message shapes) is followed where it costs nothing; the
Supabase/RLS requirement is deferred, not overruled.

---

## 3. What this two-hour track will implement

Ordered, with a hard stop at 110 minutes and 10 minutes for rehearsal. Anything not finished by then
is reported as unfinished, not claimed.

1. **`apps/api/app/main.py`** — FastAPI app factory, `CORS` limited to `http://127.0.0.1:3000`,
   `/api/v1` prefix, lifespan that starts and stops the runtime task.
2. **`apps/api/app/runtime.py`** — `VenueRuntime`: one asyncio task, 100 ms step, calls
   `engine.tick.aggregate`, keeps latest frame/state, exposes `start/pause/reset/speed/set_scenario`,
   publishes events. Uses the demo venue loaded through the existing loader. No numeric constants
   outside `config.py`.
3. **`GET /api/v1/health`** — status, engine version, venue id, tick count, integrity flag.
4. **`GET /api/v1/state`** — latest full state in the shape `apps/web/lib/types.ts` already uses
   (`Frame` + `Snapshot` + events), each zone carrying `provenance: "SIMULATED"` and `age_ms`.
5. **`WS /api/v1/ws`** — `hello`, `frame` at 5 Hz, `state` at 1 Hz, `event`; heartbeat `pong`.
   Read-only for this track: no auth, therefore **no mutating action is exposed over the socket**.
6. **`GET /api/v1/analytics/{event_id}`** — metrics computed from the recorded session in SQLite
   (attendance, peak window, peak queue, time in set A), each value labelled.
7. **SQLite store** — `apps/api/app/store/sqlite.py`: `events`, `audit`, `sessions`, `zone_state`
   tables created on startup; approve writes **audit only**; a recorded session can be listed and
   re-read. Database file `apps/api/var/sajak.db`, git-ignored.
8. **`apps/web/lib/stream/client.ts`** — reconnect with 500 ms → 10 s backoff, `ConnectionStatus`
   already renders `reconnecting`; enabled by `NEXT_PUBLIC_API_BASE_URL`.
9. **Store source switch** — `apps/web/lib/stream/store.ts` subscribes to the socket when reachable
   and keeps the local `SimEngine` when it is not. No component markup, layout, colour or copy changes;
   the existing SIMULATED badges continue to read from the frame's provenance field.
10. **Two regression tests** — one Python test that `/api/v1/state` returns a frame whose zones all
    carry provenance and an integrity check; one that approve writes exactly one audit row.
11. **`replay/s2-entry-surge.json`** — a recorded S2 session written by the runtime, so the demo still
    has a replay path with the server off.

**Explicitly out of scope for the two hours:** authentication and roles on the API, venue CRUD over
HTTP, hardware ingest, phone/GPS endpoints, plan evaluation over HTTP, PixiJS migration, and any
change to the visual design.

---

## 4. Deferred production items

These are not cancelled. They are the gap between this demo and the PRD/TRD, and each remains an open
task in `TASK.md`.

- **Next.js → whatever the final stack is.** For this track the Next.js app stays. If the PDF's
  vanilla stack is later chosen deliberately, that is a separate, sized migration, not a side effect
  of a demo deadline.
- **Supabase: project, schema, migrations, seed, RLS policies, `@supabase/ssr` sessions, JWT
  verification (`auth/jwt.py`), the owner/operator/viewer matrix and its tests** (TASK C.10, C.12,
  C.17, C.25, 0.16–0.18). The SQLite store is a demo substitute and has no tenancy model.
- **Real NodeMCU firmware and physical calibration**: IR pair wiring, debounce, direction logic,
  device tokens, `/hw/reading` ingest, dedupe, MEASURED provenance, offline buffering, direction
  accuracy trials in venue lighting (TASK F.1–F.14, 9.x in the PDF).
- **GPS tracking**: `watchPosition`, point-in-polygon on the device, accuracy gating, consent
  gating, join tokens, expiry, heartbeat throttle, the privacy tests that prove no coordinates leave
  the phone (TASK G.7–G.21). The existing `/join/[token]` page is a UI shell only.
- **Real crowd validation**: timing an actual queue, measured throughput vs simulated throughput,
  counter accuracy over many passes, the honest sim-vs-measured error table (TASK U1, U2).
- **Optional ML/LLM**: forecaster, explainer, guardrails, baseline-beats-model honesty rule
  (Phase H). Off by default and not part of this demo.
- **Realtime at scale, rate limits, structured logs, OpenAPI-generated contracts, CI, Playwright,
  accessibility audit** (TASK C.14, C.22, C.23, 0.8, 0.15, D.22, I.3).

---

## 5. Acceptance checks for the live demo

Run in this order, in front of a cold browser. Each check states what must be true; a failure is
reported, not narrated around.

**A. Both services start from a clean shell**

1. `cd apps/api && uv run uvicorn app.main:app --port 8000` reaches "Application startup complete".
2. `curl -s http://127.0.0.1:8000/api/v1/health` returns 200 with `status: "ok"` and an integrity flag.
3. `pnpm dev` serves `http://127.0.0.1:3000`, and `/login` → **Enter demo workspace** → venue list loads.

**B. The radar is fed by the server, not the browser**

4. With `NEXT_PUBLIC_API_BASE_URL` set, the connection badge shows connected, and the frame counter in
   the state payload advances.
5. Stop the API. Within 5 s the badge shows reconnecting and zones turn grey ("no information"), never
   looking calm. Restart it; the radar recovers without a page reload.
6. With the API stopped entirely, the app still runs on the local twin and the SIMULATED badge is
   visible. This is the offline fallback and must be demonstrated.

**C. The headline story**

7. Scenario S2 (entry surge) builds a queue at the entrance, the entrance joins set A, and the
   attention panel lists which indicators fired with their current value and threshold.
8. Total occupancy equals entered minus exited (integrity `ok`) at every observed tick, including
   after a capacity change.
9. Lowering Exit B capacity raises hall occupancy and the queue, and adds one timeline entry.
10. Queue panel shows the 20 vs 12 case as +8 per minute with wait time; staffing preview shows 3 staff
    → +8/min, 5 staff → 0, 6 staff → draining.

**D. Nothing is claimed beyond what is measured**

11. Every number on the radar, queue, planner and analytics screens carries a provenance label and an
    age. No screen says "safe", "safest", "danger zone", "crush" or "stampede".
12. "Approve for review" writes exactly one audit row and changes nothing else; the audit view shows it
    with actor and time.

**E. Report and replay**

13. The analytics page renders from the recorded session, and the CSV downloads with the labelled rows.
14. `replay/s2-entry-surge.json` plays with the server off, showing the REPLAY badge, and seeking to t
    matches continuous play at t.

**F. No regressions**

15. `cd apps/api && uv run pytest` still passes (68 existing + the new ones) and `uv run ruff check app tests`
    is clean.
16. `pnpm typecheck` and `pnpm build` pass, and no page's visual design, copy or layout changed.

If any of 1–16 fails at demo time, say which one and show the fallback (offline twin + replay) rather
than improvising around it.

---

## 6. Labelling warning — non-negotiable

- **Every synthetic value stays labelled `SIMULATED`.** Occupancy, density, flow, queue length, wait
  time, attention membership, plan results and staffing suggestions produced by the twin or by the
  Python runtime are simulated. The label travels with the value in the payload (`provenance`), not in
  a footnote that can be forgotten, and the radar legend must keep explaining it.
- **Configured thresholds and capacities are `ASSUMPTION`s, not safety limits.** Reference density,
  jam density, the 0.4 pps registration capacity, the 70% density trigger, the 1.2 imbalance ratio, the
  queue-length trigger, the 20 s all-clear time and the 5 s stale limit are values chosen to make the
  model behave, listed in `TASK.md` section 14. They have no physical validation. Nothing in this
  system says a zone is safe, and no label may imply that crossing a threshold means danger.
- **No value may be presented as MEASURED** unless it came from a real device packet with a device
  token and a server-assigned `received_at`. This track ships no hardware, so it ships no MEASURED
  values, and the UI's MEASURED badge stays unused.
- **Human decides.** Approve records an intention for review. It sends nothing to attendees, opens no
  gate, and triggers no actuator. If a demo slide or sentence implies otherwise, the sentence is wrong.

---

## 7. Open questions for the owner (blocking only if unanswered before coding)

1. **Confirm the UI decision.** The brief asked to keep a vanilla UI that does not exist. This document
   keeps the implemented Next.js UI instead. Confirm, or ask for a written vanilla rebuild as a
   separate scoped task.
2. **Provide the PDF if it should govern anything.** It is not in the repository; only the five markdown
   briefs are. Any PDF-specific requirement cannot be verified against a file we do not have.
3. **Demo machine and network.** SQLite and the local twin need no network; a hosted Supabase or tunnel
   would. Confirm the demo runs on this laptop, offline.
