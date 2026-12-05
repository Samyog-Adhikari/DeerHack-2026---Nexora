# SAJAK: TASK.md (v2)

**Single source of truth for all build work.** Keep this file at `docs/TASK.md` and keep it **tracked in Git** (task 0.2). Update it every time a task starts, finishes or changes.
**Requirements sources:** `PRD.md` (FR-xx, priorities, milestones M0-M9), `TRD.md` (TR-xx, API, schema, tests), `ARCHITECTURE.md`, `TECH_STACK.md`, Final Implementation Plan (PDF).
**Rule when documents disagree:** PRD and TRD win over the PDF. Conflicts are listed in the Decision log (section 17) and must be closed before the task that depends on them.

---

## 1. How to use this file

**Status markers**
| Marker | Meaning |
|--------|---------|
| `[ ]` | Not started |
| `[~]` | In progress |
| `[x]` | Done (the done-when line was verified) |
| `[!]` | Blocked (reason goes in the Blockers log) |
| `[-]` | Cut (reason goes in the Decision log) |

**Owner tags:** `ENG` engine and backend, `FE` frontend and phone page, `HW` hardware and firmware, `SCI` science, AI and pitch, `ALL` whole team.

**Priority tags (aligned with PRD section 4):** `P0` must ship, `P1` should ship, `P2` stretch.

**Task format:** `ID | Task | Owner | Pri | Req | Effort | Done when`. `Req` lists the PRD or TRD requirement the task satisfies; the traceability table (section 16) is generated from this column.

**Working rules**
1. Work in phase order. A phase starts when the previous Gate is passed, unless the task says it can run in parallel.
2. One task `[~]` per person at a time.
3. A task is `[x]` only when its done-when line is true, not when the code is written.
4. If a task takes more than 2x its estimate, stop and write it in the Blockers log.
5. Never drop: engine correctness, provenance labels, the "human decides" rule, the offline replay path.
6. Pin versions on day one (`pnpm-lock.yaml`, `uv.lock`); do not upgrade during the build.
7. **Verify before redoing.** If something already exists in the repo, run its done-when check; if it passes, tick it and move on (task 0.0).

---

## 2. Progress dashboard

| Phase | Focus | Est. effort (all) | P0 effort | Status | Done / Total |
|-------|-------|-------------------|-----------|--------|--------------|
| 0 | Foundations, CI, spikes (M0) | 10.2 h | 9.4 h | Verify first (task 0.0) | 0 / 19 |
| A | Venue and engine core (M1) | 11.7 h | 11.0 h | Not started | 0 / 23 |
| B | Simulator and runtime (M2) | 8.7 h | 8.7 h | Not started | 0 / 16 |
| C | API, realtime, roles, audit (M2) | 14.4 h | 10.6 h | Not started | 0 / 25 |
| D | Radar dashboard (M3) | 13.7 h | 12.2 h | Not started | 0 / 24 |
| E | Scenarios, queue, compare, planner (M4) | 14.2 h | 9.2 h | Not started | 0 / 21 |
| F | Hardware Tier 1 then 2 (M7) | 14.4 h | 0.0 h | Not started | 0 / 14 |
| G | Analytics and phones (M5, M6) | 14.2 h | 0.0 h | Not started | 0 / 21 |
| H | AI layer (M9, optional) | 4.8 h | 0.0 h | Not started | 0 / 6 |
| S | Stretch | 6.0 h | 0.0 h | Not started | 0 / 3 |
| I | Freeze and rehearse (M8) | 9.9 h | 9.4 h | Not started | 0 / 14 |
| U | Upgrades U1-U7 | 15.5 h | 6.0 h | Not started | 0 / 7 |
| **All** | | **137.6 h** | **76.4 h** | | **0 / 193** |

**Effort note.** Effort is person-hours summed across all owners, generated from the Effort column (ranges use the midpoint). The PDF estimated 28 to 36 hours for its smaller scope; covering every PRD and TRD requirement raises the total, so check the P0 figure against the time available before starting (checkpoint U5). Priority counts: P0 = 125, P1 = 56, P2 = 12 tasks.

**Current phase:** Phase 0, starting with task 0.0 (repo audit). Counts show `0 / N` until the audit has been run; do not trust them as real progress before then.

### 2.1 PRD milestone mapping

| PRD milestone | Exit criteria (PRD section 9) | Phase(s) |
|---------------|-------------------------------|----------|
| M0 Foundations | App boots; login works; demo venue loads | 0 |
| M1 Engine core | All engine tests pass | A |
| M2 Simulator + API + stream | Dashboard receives live frames | B, C |
| M3 Radar | Every visual shows what, source, age, certainty | D |
| M4 Queue + Compare + Planner | Hand examples match panel | E |
| M5 Analytics + Report | Report renders from a recorded session | G (analytics tasks) |
| M6 Phone + GPS | Three phones appear | G (phone tasks) |
| M7 Hardware ingest | MEASURED counts on radar | F |
| M8 Freeze | Demo repeats online and offline | I |
| M9 AI (optional) | Baseline comparison shown honestly | H |

PDF order puts hardware (F) before analytics and phones (G); PRD and TRD put phones and analytics first. Either order works because F is blocked only by the hardware endpoint (C.5).

### 2.2 Priority reconciliation with the PRD

| PRD module | PRD priority | v1 of this file | Now |
|------------|--------------|-----------------|-----|
| Venue Monitor, Radar, Twin and Simulator, Queue, Scenario Compare, Set logic | P0 | P0 | P0 |
| Auth and roles (login, owner/operator/viewer, audit) | P0 | P1 for JWT, RLS | **P0** |
| Resource Planner | P1 | P0 | **P1** (staffing rule, planner panel, staff adjust, saved assignments) |
| Event Analytics and Report | P1 | P0 | **P1** |
| Phone join and GPS | P1 | P1 and P0 mixed | **P1** (shake is P2: FR-P6 is optional) |
| Hardware ingestion endpoint and firmware Tier 1 | P1 | P0 | **P1** (Tier 2 and 3 are P2) |
| AI layer | P2 | P2 | P2 |
| Venue layout editor, geo overlay | P2 | missing | **P2** (Phase S) |

Planned effort is now re-baselined (section 2 note). The PDF's "never cut U3, U4, U5" rule depends on the planner (P1) and the report (P1). Open decision D9: if U3 and U4 stay, treat those two P1 items as must-have.

---

## 3. Repo audit (fill in during task 0.0)

The documents and this plan cannot see your repository. Run the commands, fill in the table, tick every Phase 0 task whose done-when already passes, and then update the dashboard counts.

```bash
git status --short                        # what is untracked or modified
git ls-files docs/TASK.md                 # empty output means TASK.md is NOT tracked
git log --oneline -10
ls apps apps/web apps/api packages supabase venues replay docs 2>/dev/null
(cd apps/api && uv run pytest -q)         # does the API test setup run?
(cd apps/api && uv run ruff check .)
(cd apps/web && pnpm lint && pnpm test -- --run && pnpm build)
ls .github/workflows 2>/dev/null          # is there a CI workflow?
supabase status 2>/dev/null               # local stack up?
```

| Item | Expected | Found (yes / partial / no) | Evidence | Matching task | Ticked |
|------|----------|----------------------------|----------|---------------|--------|
| Monorepo folders | per directory plan | | | 0.1 | `[ ]` |
| `docs/TASK.md` tracked in Git | listed by `git ls-files` | | | 0.2 | `[ ]` |
| Root scripts, workspace | `pnpm dev` runs both apps | | | 0.3 | `[ ]` |
| FastAPI app and `/health` | 200 OK | | | 0.4 | `[ ]` |
| pytest, ruff, hypothesis | `uv run pytest` runs | | | 0.5 | `[ ]` |
| Next.js, Tailwind, shadcn | page renders a `card` | | | 0.6 | `[ ]` |
| Lint, Vitest, Playwright config | commands run | | | 0.8 | `[ ]` |
| `venues/demo-venue.json` | validates | | | 0.10 | `[ ]` |
| `.env.example` files | present | | | 0.11 | `[ ]` |
| CI workflow | green run exists | | | 0.15 | `[ ]` |
| Supabase migrations and seed | `supabase db reset` works | | | 0.16, 0.17 | `[ ]` |
| Login and middleware | redirect and login work | | | 0.18 | `[ ]` |

---

## Phase 0: Foundations, CI and spikes (PRD M0)

**Goal:** Repo is clean and tracked, both apps boot, CI runs, schema and auth shell exist, spike result is recorded.

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| 0.0 | **Repo audit.** Run the commands in section 3, fill the audit table, tick existing work, update dashboard counts | ENG | P0 | M0 | 30 min | Audit table filled; no Phase 0 task is redone if its check already passes |
| 0.1 | Create or confirm monorepo skeleton (`apps/web`, `apps/api`, `packages/contracts`, `supabase`, `venues`, `replay`, `docs`) | ENG | P0 | M0 | 20 min | Folder tree matches the directory plan, including `apps/web/app/(app)/venues/page.tsx` for the venue list |
| 0.2 | Git hygiene: `.gitignore`, `README.md`, the four requirement docs in `docs/`, **`git add docs/TASK.md` and commit** | ENG | P0 | M0 | 15 min | `git ls-files docs/TASK.md` lists the file; `git status` shows no untracked docs |
| 0.3 | Root `package.json`, `pnpm-workspace.yaml`, optional `turbo.json`, single `dev` script for web and api | ENG | P0 | M0 | 20 min | `pnpm dev` starts both |
| 0.4 | Init FastAPI with `uv` (`pyproject.toml`, `uv.lock`), `main.py`, `GET /health` | ENG | P0 | TR-6 | 25 min | `/health` returns 200 and reports Supabase and LLM status as unknown or ok |
| 0.5 | Set up `ruff`, `pytest`, `pytest-asyncio`, `hypothesis` | ENG | P0 | M0 | 15 min | `uv run pytest` runs one dummy test |
| 0.6 | Init Next.js (App Router, TypeScript, Tailwind) and shadcn components from `TECH_STACK.md` 2.2 | FE | P0 | M0 | 30 min | Home page renders a shadcn `card` |
| 0.7 | Install Magic UI components (Number Ticker, Animated List, Blur Fade, Dot Pattern) | FE | P1 | M0 | 15 min | Each renders on a scratch page |
| 0.8 | ESLint, Prettier, Vitest, Playwright config | FE | P0 | M0 | 20 min | `pnpm lint`, `pnpm test`, `pnpm exec playwright test --list` run |
| 0.9 | **Pixi spike:** 500 interpolated particles at 5 Hz server updates in `@pixi/react` (client-only) | FE | P0 | TR-2 | 2 h | 30+ fps on a mid-range laptop; if it fails, switch to plain Canvas 2D with the same scene model and log it |
| 0.10 | Write `venues/demo-venue.json`: five zones, door1, door2, exits; capacities, areas, reference and jam densities; mark the registration service point (`is_service_point`, `per_staff_rate_pm`) and a zone of kind `waiting`; `geo_polygon` null | ENG | P0 | FR-V1, FR-V4 | 30 min | Passes the venue schema (A.1) and validation (A.18) |
| 0.11 | `.env.example` for web and api from `TECH_STACK.md` section 8 | ENG | P0 | M0 | 10 min | Both apps read config without errors |
| 0.12 | Supabase project (cloud) or local stack (`supabase start`) | ENG | P1 | TR-6 | 30 min | Local stack starts |
| 0.13 | `ProvenanceBadge` and `DataAge` style spec (MEASURED, ESTIMATED, SIMULATED, ASSUMPTION; age turns amber then grey) | FE | P0 | FR-M7 | 20 min | One-page spec agreed by FE and SCI |
| 0.14 | Fill the Assumptions register (section 14) with first-draft values | SCI | P0 | FR-A1 | 30 min | Every threshold has a value and an ASSUMPTION label |
| 0.15 | **CI workflow** (GitHub Actions): API job (`ruff`, `pytest`), web job (lint, typecheck, `vitest`, `build`), contracts-drift job (regenerated types equal committed types) | ENG | P0 | M0 | 45 min | Workflow committed; a pushed branch shows a green run; on a throwaway branch a deliberately failing test turns the run red, then the branch is deleted |
| 0.16 | Supabase migrations from `TRD.md` section 5, all tables and check constraints (moved from old C.9) | ENG | P0 | FR-V2, FR-U1 | 45 min | `supabase db reset` applies cleanly |
| 0.17 | `seed.sql`: demo venue and three test users with `venue_members` roles owner, operator, viewer | ENG | P0 | FR-V4, FR-U1 | 30 min | Seed loads; each test user can sign in |
| 0.18 | **Auth shell** (moved from old D.16): login page, Supabase session, `@supabase/ssr` middleware protecting operator routes, `/venues` list, demo-mode bypass flag | FE | P0 | FR-U1, M0 | 1 h | Unauthenticated user is redirected; login works; demo venue appears in the list |

**Gate 0 (PRD M0):** app boots, login works, demo venue loads, CI is green, spike result recorded.

---

## Phase A: Venue and engine core (PRD M1)

**Goal:** All maths is correct, pure Python and tested. `engine/` imports no database, network or UI modules.

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| A.1 | Pydantic schemas: `venue.py` (zone, connection, service point), `reading.py`, `zone_state.py` | ENG | P0 | FR-V1 | 30 min | Demo venue JSON loads; bad JSON gives field-level errors |
| A.2 | Venue loader and graph build; one model shared by simulator, engine and API | ENG | P0 | FR-V1, FR-V2 | 30 min | Changing the JSON changes the venue with no code edits |
| A.3 | `engine/state.py`: venue state container (occupancy, rolling windows) with clone support | ENG | P0 | TR-4 | 30 min | State clones independently (needed for plan evaluation) |
| A.4 | `engine/conservation.py`: N(t+dt) = N(t) + in - out; `integrity.ok` and `delta` | ENG | P0 | FR-M2, TR-5 | 30 min | Invariant returns pass/fail with the delta |
| A.5 | `engine/flow.py`: occupancy, density = N / area, arrivals and departures over a 30 s window | ENG | P0 | FR-M2, FR-M3, FR-M4 | 30 min | Hand-calculated cases match |
| A.6 | `engine/queue.py`: growth = arrival - service; wait = q / service; time to clear = q / (service - arrival) | ENG | P0 | FR-Q1 | 30 min | 20 vs 12 gives +8 per minute; clear time undefined when service <= arrival |
| A.7 | `engine/indicators.py`: I1 growth (3 consecutive 10 s windows), I2 density (>= 70% of reference), I3 imbalance (> 1.2 over 30 s), I4 queue (> configured length) | ENG | P0 | FR-A1 | 45 min | Each indicator has a positive and a negative case |
| A.8 | `engine/attention.py`: join A at >= 2 indicators; leave only after 20 s all-clear | ENG | P0 | FR-A2 | 30 min | Matches `ARCHITECTURE.md` section 7; flicker test passes |
| A.9 | `engine/sets.py`: neighbourhood, A, U, complement ("not flagged"), partition, plan difference | ENG | P0 | FR-C2 | 45 min | Hypothesis: partition disjoint and union equals the full set |
| A.10 | Unmeasured set U: no data, age over 5 s, or fault (including `sensor_ok = false`) | ENG | P0 | FR-M8 | 20 min | A stale or faulted zone is in U and never in the complement |
| A.11 | `engine/staffing.py`: needed = ceil(a / s) | ENG | P1 | FR-R1 | 15 min | 20 / 4 gives 5; 3 staff gives a +2 suggestion |
| A.12 | `engine/tick.py`: 1 s aggregate cycle returning zone states, sets A and U, queue data, integrity | ENG | P0 | FR-M2 | 45 min | One call returns the full venue state object |
| A.13 | Carry provenance, age and quality through every engine output | ENG | P0 | FR-M7, TR-8 | 20 min | No output value lacks source, age and quality |
| A.14 | Unit tests: conservation, density and flow, queue, staffing | ENG | P0 | FR-M2, FR-Q1, FR-R1 | 45 min | All green |
| A.15 | Unit tests: indicators, hysteresis, sets (hypothesis) | ENG | P0 | FR-A1, FR-A2 | 45 min | All green |
| A.16 | Test that `engine/` imports no database, network or UI modules | ENG | P0 | ADR | 15 min | Test fails if a forbidden import is added |
| A.17 | Config review with SCI: every threshold and rate is in config (TRD section 12), labelled ASSUMPTION | SCI | P0 | FR-A1 | 20 min | No hard-coded thresholds in code |
| A.18 | **Venue config validation (FR-V3):** unique zone ids; unique connection ids; connections reference existing zones; area > 0; reference density > 0; capacity > 0 (see D1); allowed `kind` values; at least one `source` zone and at least one `exit` zone; proposed extra rule: every zone reachable from a source | ENG | P0 | FR-V3 | 45 min | One table-driven test per rule; each failure names the field; demo venue passes |
| A.19 | **Rising arrival-rate flag:** arrivals trend up over three consecutive windows at a service point | ENG | P0 | FR-Q2 | 25 min | Rising and non-rising series tested; flag clears when the trend stops |
| A.20 | **Waiting-area occupancy:** zones of kind `waiting` report occupancy inside the queue data | ENG | P0 | FR-Q3 | 20 min | Test: waiting zone occupancy matches particle count; non-waiting zones are not reported there |
| A.21 | **Per-door directional counts in engine output:** in and out per connection (cumulative and 30 s), source per connection, venue total occupancy | ENG | P0 | FR-M1, FR-M2 | 30 min | Door 1 in 14, out 3 appears exactly in the state message |
| A.22 | **Engine event records:** flag raised and cleared, source fault and recovery, integrity violation, as pure return values | ENG | P0 | FR-M9 | 30 min | Each transition returns one event record with time and zone |
| A.23 | **Staffing effect preview:** service = min(connection capacity, staff x per-staff rate); returns growth, wait and time to clear for a staff count | ENG | P1 | FR-R2 | 25 min | 3 staff gives +8 per minute; 5 gives 0; 6 drains; staff beyond connection capacity gives no further gain |

**Gate A (PRD M1):** `uv run pytest` green; conservation holds on every hand case; engine has no I/O imports.

---

## Phase B: Simulator and runtime (PRD M2, part 1)

**Goal:** Particles walk the zone graph, throughput limits form queues, the operator can control the run, and sessions replay with seek.

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| B.1 | `sim/graph.py`: route graph from venue JSON | ENG | P0 | FR-S1 | 30 min | Routes exist between all zones |
| B.2 | `sim/particles.py`: NumPy arrays, `numpy.random.Generator(PCG64(seed))`, no wall-clock randomness | ENG | P0 | FR-S4, TR-4 | 45 min | Same seed gives identical runs |
| B.3 | Speed rule: v = max(v_min, v_free x (1 - density / jam_density)) | ENG | P0 | FR-S1 | 30 min | Speed drops as density rises |
| B.4 | `sim/throughput.py`: token bucket per connection refilled at `capacity_pps` | ENG | P0 | FR-S1 | 45 min | Arrivals above capacity build a queue |
| B.5 | Crossing events feed the engine as connection counts | ENG | P0 | FR-S1 | 30 min | Engine counts equal particle crossings exactly |
| B.6 | Scenario S1: balanced venue | ENG | P0 | FR-S2 | 20 min | No attention markers appear |
| B.7 | Scenario S2: entry surge (door 1 saturates; I1, I3, I4 fire; Entrance joins A) | ENG | P0 | FR-S2, G2 | 30 min | Attention marker appears before total occupancy reaches capacity |
| B.8 | Scenario S3: slow exit | ENG | P0 | FR-S2 | 20 min | Hall occupancy trend turns upward |
| B.9 | Tests: conservation in S1 to S3; determinism with a fixed seed | ENG | P0 | FR-M2, FR-S4 | 30 min | All green |
| B.10 | Simulation parameters (free speed about 1.3 m/s, jam density per zone) in config | ENG | P0 | FR-S1 | 15 min | No magic numbers in code |
| B.11 | **`VenueRuntime`** (TRD 4.1): one asyncio task, 100 ms step, inbox queue with a single writer to engine state, speed multiplier | ENG | P0 | TR-4 | 45 min | Hardware and phone inputs are applied at the next tick without locks |
| B.12 | **Run controls:** start, pause, reset, speed (for example 0.5x, 1x, 2x, 5x, 10x), scenario select | ENG | P0 | FR-S3 | 45 min | Pause freezes state and time; reset reproduces the first run exactly; speed changes pacing, not results |
| B.13 | **Live capacity change:** set a connection's capacity at runtime; resets to the venue value on reset | ENG | P0 | FR-S3 | 30 min | Reducing Exit B at runtime builds a queue and raises hall occupancy (see D1 for zero) |
| B.14 | **Session recorder:** records `(t, crossings, overrides)` including control and capacity actions | ENG | P0 | FR-S4 | 30 min | A recorded S2 session saves to `replay/` |
| B.15 | **Replay player:** feeds the engine recorded inputs; play, pause, seek(t), speed | ENG | P0 | FR-S4 | 1 h | Replay yields the same `zone_state` series as the live run; seek(t) equals continuous play at t |
| B.16 | `SIMULATED` provenance on every simulated particle and derived value | ENG | P0 | FR-S5 | 15 min | Test: no simulator output without the label |

**Gate B:** S2 builds a queue headless; pause, reset, speed, capacity change and replay seek all pass tests; conservation never fails.

---

## Phase C: API, realtime, roles, audit (PRD M2, part 2, plus auth)

**Goal:** Live stream works; every mutating endpoint is role-checked; every audited action writes a record. Paths follow `TRD.md` section 6 (`/api/v1`).

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| C.1 | App factory, routers, lifespan, CORS allow-list, `config.py`, `/api/v1` prefix | ENG | P0 | TR-6 | 30 min | App starts from env config |
| C.2 | `ingest/validate.py`: strict Pydantic models, range checks (0 <= count_in <= 50 per packet), extra fields forbidden on device payloads | ENG | P1 | FR-H2 | 20 min | Malformed and out-of-range packets rejected and logged |
| C.3 | `ingest/dedupe.py`: reject repeated `(device_id, sequence_id)`; accept out-of-order within a window of 100; a gap marks `quality = suspect` | ENG | P1 | FR-H2 | 25 min | Duplicate not double counted; buffered replay after link loss accepted |
| C.4 | `ingest/provenance.py`: server sets `received_at`, provenance, quality | ENG | P1 | FR-H3, TR-8 | 20 min | Device time is never trusted |
| C.5 | `POST /hw/reading` with `X-Device-Token`; responses 202, 409, 422, 401 | ENG | P1 | FR-H1 | 30 min | Valid packet updates door 1 counts |
| C.6 | `stream/hub.py` and `frames.py`: WebSocket with `hello`, `subscribe`, `frame` at 5 Hz, `state` at 1 Hz, `event`, `pong`; JWT verified before `subscribe`; heartbeat 5 s | ENG | P0 | TR-1, FR-U1 | 1 h | Test client receives all message types; bad JWT is refused |
| C.7 | `GET /events/{id}/state` and `GET /queue/{event_id}` | ENG | P0 | FR-Q1, FR-M2 | 30 min | REST snapshot equals the latest WebSocket state |
| C.8 | `store/base.py` and `memory_store.py` | ENG | P0 | TR-6 | 30 min | App runs fully with no Supabase |
| C.10 | RLS policies (select-only for members; server-only tables `readings`, `participants`) | ENG | P0 | FR-U2 | 30 min | Viewer cannot write; non-member cannot read; checked with SQL tests |
| C.11 | `store/supabase_store.py`: batched, sampled `zone_state` and `readings` writes; auto-switch to memory with a "not saving" flag | ENG | P1 | TR-6 | 45 min | Cutting the network keeps the demo running; writes flush on return |
| C.12 | `auth/jwt.py`: verify signature, expiry, audience of the Supabase JWT | ENG | P0 | FR-U1 | 30 min | No token gives 401 |
| C.13 | `/health` and `/status` (per-source last seen, persistence mode, subscriber count, integrity flag, buffered-packet replay status) | ENG | P0 | FR-M6 | 30 min | Status lists each source with age and link OK or fault |
| C.14 | Export `openapi.json`; generate TS types (`packages/contracts/generate.sh`) | ENG | P0 | ADR | 20 min | `types.gen.ts` compiles in web; CI drift job passes |
| C.15 | **Events:** `POST /events` and `POST /events/{id}/end`; modes live, simulated, replay; seed stored | ENG | P0 | FR-S4 | 45 min | Event row created with mode and seed; end sets `ended_at` |
| C.16 | **Sim control API:** `POST /sim/{event_id}/control` (start, pause, reset, speed, scenario) and `POST /sim/{event_id}/capacity`; same actions over WebSocket `sim.control` and `sim.set_capacity` | ENG | P0 | FR-S3 | 45 min | Operator can run each action; a viewer is refused |
| C.17 | **Role resolution and guard:** `require_role` reads `venue_members`; owner includes operator rights; applies the matrix in section 13 to REST and WebSocket | ENG | P0 | FR-U1, FR-U2 | 45 min | Every mutating route declares its allowed roles |
| C.18 | **Audit writer** used by all audited actions (section 13); works in memory fallback | ENG | P0 | FR-U3 | 30 min | Record holds venue, event, actor, time, action, details |
| C.19 | **Venue CRUD:** `GET /venues`, `POST /venues` (owner), `PUT /venues/{id}` (owner or operator); validated by A.18; audited | ENG | P0 | FR-V2, FR-V3, FR-U3 | 45 min | Invalid config rejected with field errors; valid save writes `venue_created` or `venue_updated` |
| C.20 | **Device registration:** `POST /devices` (owner); token shown once; hash stored with pepper; bound to its `device_id` and `conn_id`; audited | ENG | P1 | FR-U3, FR-H1 | 30 min | Token works only for its own device; `device_registered` written |
| C.21 | **Event publishing:** runtime sends engine events, source faults and scenario or capacity changes to WebSocket `event` messages and stores them for the timeline | ENG | P0 | FR-M9 | 30 min | Stopping hardware yields a "source fault" event; a scenario change yields a "scenario change" event |
| C.22 | Structured logs with `request_id`, `event_id`, `device_id`; no request bodies for participant endpoints | ENG | P1 | TRD 11, TR-7 | 30 min | Log sample reviewed; no coordinates or bodies present |
| C.23 | Rate limits per IP and per token on `/join/validate`, `/participants/*`, `/hw/reading` | ENG | P1 | TRD 8 | 30 min | Burst test returns 429 |
| C.24 | **Replay recording to file** through the store interface when Supabase is off | ENG | P0 | TR-6, FR-S4 | 30 min | A session recorded offline replays offline |
| C.25 | **Role matrix tests:** every mutating endpoint x owner, operator, viewer, non-member; device token for another device is refused | ENG | P0 | FR-U2 | 1 h | Viewer gets 403 on every mutation; operator gets 403 on `POST /venues` and `POST /devices`; non-member sees nothing |
| C.26 | **Audit tests:** each audited action writes exactly one record with actor and time; refused (403) actions write none; approve changes no table except the audit log | ENG | P0 | FR-U3, FR-C4 | 45 min | All green, one test per action |

(`C.9` moved to `0.16`.)

**Gate C (PRD M2):** live stream from the simulator; role matrix and audit tests green; duplicate packets rejected; app survives Supabase being off.

---

## Phase D: Radar dashboard (PRD M3)

**Goal:** Every visual shows what, from where, how recent, how certain.

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| D.1 | `lib/stream/client.ts`: WebSocket with auth token, reconnect with backoff 500 ms to 10 s, resubscribe, "reconnecting" status | FE | P0 | TR-6 | 30 min | Killing the API shows the status and recovers |
| D.2 | `lib/stream/store.ts` (zustand) with selectors per component | FE | P0 | TR-1 | 30 min | Store updates from frames, state and events |
| D.3 | Stale rule: no message for 5 s marks all zones unmeasured | FE | P0 | FR-M8 | 20 min | Stopping the stream turns zones grey |
| D.4 | `RadarCanvas.tsx` (Pixi, `ssr: false`) with the layer order from `TECH_STACK.md` 3.5 | FE | P0 | TR-2 | 45 min | Empty scene mounts and cleans up on unmount |
| D.5 | `interpolate.ts`: 5 Hz frames to 60 fps | FE | P0 | TR-2 | 30 min | Smooth motion, no jumps |
| D.6 | `ZoneLayer`: density shading, colour-blind safe sequential scale | FE | P0 | FR-M3 | 30 min | Passes a colour-blind simulation check |
| D.7 | `UnmeasuredOverlay`: grey hatch plus the text "no information" | FE | P0 | FR-M8 | 20 min | Set U zones never look safe |
| D.8 | `FlowArrowsLayer`: width by flow | FE | P0 | FR-M4 | 30 min | Arrow width tracks flow |
| D.9 | `ParticleLayer`: colour by source (SIMULATED, MEASURED-driven, phone ESTIMATED); SIMULATED badge visible | FE | P0 | FR-S5, TR-2 | 30 min | 500 particles at 30+ fps; legend explains colours |
| D.10 | `AttentionMarkers`: amber ring plus icon, static, no flashing | FE | P0 | FR-A3 | 20 min | Marker present for each zone in A |
| D.11 | `HtmlOverlay`: labels, tooltips, badges as real HTML | FE | P0 | FR-M7 | 30 min | Screen reader reads zone, value and badge |
| D.12 | `ProvenanceBadge`, `DataAge`, `ConnectionStatus` components; data-source status strip (link OK or fault, last-seen age, buffered replay status) | FE | P0 | FR-M6, FR-M7 | 45 min | Every number on screen has a badge and an age |
| D.13 | `Legend` always visible; `LimitsLine` on every page | FE | P0 | FR-M7, U7 | 20 min | Present on every screen |
| D.14 | `ZoneDetailSheet`: occupancy, density, arrivals vs departures, queue, source and age | FE | P0 | FR-M3 | 45 min | Click on a zone opens the sheet |
| D.15 | App layout: sidebar, status strip, venue page route | FE | P0 | M3 | 30 min | Navigation reaches every planned page |
| D.16 | **Role-aware UI:** viewers see run, edit and approve controls disabled with a "read-only" note; role read from the session and venue membership | FE | P0 | FR-U2 | 30 min | A viewer account cannot trigger any mutation from the UI |
| D.17 | **Door counts panel:** per doorway in and out with direction arrows, cumulative and 30 s, source badge; venue total occupancy ticker | FE | P0 | FR-M1, FR-M2 | 45 min | Door 1 shows "in 14, out 3" from the stream with the right badge |
| D.18 | **Selected-zone detailed chart:** occupancy, arrivals vs departures, queue over time in the sheet; rolling history buffer in the store; sparklines on cards | FE | P0 | FR-M5 | 1 h | Chart updates live for the selected zone; series carry source badges |
| D.19 | **Attention explanation:** selecting a marker lists indicators I1 to I4 that fired with current value vs threshold | FE | P0 | FR-A3 | 30 min | S2 shows which indicators fired for Entrance |
| D.20 | **Integrity warning banner** when the conservation check fails | FE | P0 | FR-M2 | 20 min | Injected violation shows a visible warning |
| D.21 | **Wording lint test:** fails if UI strings contain "safe", "safest", "danger zone", "crush zone", "stampede detected"; uses "attention region" and "not flagged" | FE | P0 | FR-A4 | 30 min | Test runs in CI; allowlist only for negations on the limits slide |
| D.22 | Accessibility pass: keyboard reachable controls, WCAG AA contrast, colour never the only signal (axe check) | FE | P1 | NFR | 45 min | Axe run clean on radar, queue and scenarios pages |
| D.23 | **Admin page, venue JSON editor** with live validation errors from A.18; saves through `PUT /venues` | FE | P0 | FR-V2, FR-V3 | 1 h | Invalid JSON shows field errors; a valid edit changes the radar after reload |
| D.24 | **Admin page, device registration and replay upload** (owner only for devices) | FE | P1 | FR-U3, FR-S4 | 45 min | Token is shown once; uploaded replay appears in the replay list |

**Gate D (PRD M3):** S2 shows queue, attention marker with reasons and trend; stale data turns grey; legend visible; wording lint green.

---

## Phase E: Scenarios, queue, compare, planner (PRD M4)

**Goal:** S4 and S5 work and match hand examples. Approve writes a log and nothing else.

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| E.1 | `engine/plan_eval.py` analytic level: load = flow_in x split; utilisation = load / capacity; derive A_plan from I2 to I4; newly flagged = A_plan minus A_baseline; relieved = A_baseline minus A_plan | ENG | P0 | FR-C1, FR-C2 | 1 h | Hand-worked example matches |
| E.2 | `POST /plans/evaluate` on a cloned state; label "scenario for review under stated assumptions" | ENG | P0 | FR-C3, TR-3 | 30 min | Analytic result in under 200 ms |
| E.3 | `POST /plans/approve`: audit record only (`plan_approved_for_review`) | ENG | P0 | FR-C4 | 20 min | Test proves no other side effects |
| E.4 | Safety test: no code path sends data to attendees or controls an actuator | ENG | P0 | FR-C4, FR-AI3 | 30 min | Test scans routes and outbound calls |
| E.5 | Scenarios S4 (plan compare) and S5 (20 arrivals vs 12 served) | ENG | P0 | FR-S2 | 30 min | Both load from the picker |
| E.6 | `QueuePanel`: arrival, service, net growth per minute, wait, time to clear | FE | P0 | FR-Q1 | 45 min | 20 vs 12 shows +8 per minute |
| E.7 | `ComparePanel` with plan split slider: baseline vs plan, projected load vs assumed capacity, newly flagged and relieved lists, "scenario for review" label | FE | P0 | FR-C1, FR-C2, FR-C3 | 1 h | Switching a plan updates the panel in under 1 s |
| E.8 | `PlannerPanel`: per service point current staff, per-staff rate, arrival rate, suggested staff, "suggestion for review" | FE | P1 | FR-R1 | 45 min | Shows 5 needed, +2 suggested |
| E.9 | "Approve for review" button (plain, serious) with confirmation "logged, nothing sent" | FE | P0 | FR-C4 | 20 min | Approve adds one audit entry and nothing else |
| E.10 | `EventTimeline`: flags raised and cleared, plans evaluated, approvals, **source faults, scenario and capacity changes**; icon plus text, not colour only | FE | P0 | FR-M9 | 45 min | Unplugging the device and switching scenario each add an entry |
| E.11 | Partition warning text: a split does not prove two usable routes exist | FE | P0 | FR-C3 | 10 min | Visible in the compare view |
| E.12 | Fast-forward plan evaluation: clone simulator and engine, run 120 s at 10x without sleeping | ENG | P1 | TR-3 | 1.5 h | Peak queue and attention sets compared; under 1 s |
| E.13 | **Rising-arrival alert in the UI:** badge in the queue panel and a timeline entry; static style | FE | P0 | FR-Q2 | 25 min | Shown in S2 when arrivals trend up; no flashing |
| E.14 | **Waiting-area occupancy** row or card in the queue view | FE | P0 | FR-Q3 | 25 min | Waiting zone occupancy visible with a badge |
| E.15 | **Scenario run controls UI:** scenario picker S1 to S6, start, pause, reset, speed; disabled for viewers | FE | P0 | FR-S3 | 45 min | Each control changes the run; SIMULATED badge shown |
| E.16 | **Live capacity sliders UI** per connection with baseline marker and reset | FE | P0 | FR-S3 | 45 min | Lowering Exit B changes the radar; entry appears in the timeline |
| E.17 | **Replay scrub bar:** play, pause, seek, speed; REPLAY badge and timestamp | FE | P0 | FR-S4 | 1 h | Scrubbing to t shows the recorded state at t |
| E.18 | **Staff adjustment with queue impact:** adjust staff per service point and see projected growth, wait and clear time (uses A.23) | FE | P1 | FR-R2 | 45 min | 3 staff shows +8 per minute; 5 staff shows 0; a note appears when capacity caps the gain |
| E.19 | **Persist plans:** save plan name, `split_ratios`, `staff_assignment` and each `plan_results` row | ENG | P1 | FR-R3 | 45 min | Plan round-trips with staff assignment intact (see D4 for the route design) |
| E.20 | **Load and save plan UI** with staff assignments | FE | P1 | FR-R3 | 30 min | Reloading a plan restores splits and staff counts |
| E.21 | **Audit log view** (read-only, for viewers and supervisors): actor, action, time, details | FE | P1 | FR-U3 | 45 min | Shows venue edits, device registration, scenario starts and approvals |

**Gate E (PRD M4):** S4 and S5 work; suggestion equals hand calculation; Approve only logs; scenario controls, capacity sliders and replay bar work.

---

## Phase F: Hardware Tier 1, then Tier 2 (PRD M7)

**Goal:** At least one real MEASURED signal on the radar. Requires C.5 (and C.20 for registration).

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| F.1 | Parts check against PDF section 9.1; order missing sensors and LEDs | HW | P1 | FR-H1 | 30 min | All parts on the table |
| F.2 | Wire doorway 1: IR A on D5, IR B on D6, sensors on 3V3, green LED D1, red LED D2 with 220 ohm; keep D3, D4, D8 free | HW | P1 | FR-H1 | 45 min | Sensor outputs read on the serial monitor |
| F.3 | Firmware: poll about 2 ms, debounce about 30 ms, A then B = ENTER, B then A = EXIT, discard after about 1.5 s | HW | P1 | FR-H1 | 1.5 h | A single slow pass counts once |
| F.4 | Wi-Fi, device token, POST every 1 s with `device_id`, `sequence_id`, `door_id`, `count_in`, `count_out`, `interval_ms`, `sensor_ok`, `uptime_s` | HW | P1 | FR-H1 | 1 h | Counts arrive at `/hw/reading` |
| F.5 | LED behaviour: green link OK, red blink on fault | HW | P1 | FR-M6 | 20 min | Matches the spec |
| F.6 | Integrate as scenario S6: door 1 source switches to hardware; badge MEASURED | ENG | P1 | FR-H3, TR-1 | 30 min | Counts on door 1 within 2 s of the pass |
| F.7 | Offline behaviour: node silent over 5 s turns its zone grey within 10 s; door reverts to simulator with a banner | ENG | P1 | FR-H4, FR-M8 | 30 min | Never shown as safe |
| F.8 | Direction accuracy test (20 passes each way, at least 18 of 20) | HW | P1 | FR-H1 | 30 min | Result recorded in PDF Appendix C.2 |
| F.9 | Wi-Fi loss test: 20 s offline with buffered replay | HW | P1 | FR-H2 | 30 min | Totals match; no duplicates |
| F.10 | Test with stage objects in demo-room lighting; shade the doorway | HW | P1 | FR-H1 | 30 min | Stable counts in venue lighting |
| F.11 | **Tier 2:** second doorway on D7 and D0 (Outside to Entrance to Hall chain) | HW | P2 | FR-H1 | 2.5 h | Both doors reach the dashboard |
| F.12 | **Tier 3 (stretch):** offline buffer with buzzer, OLED, HC-SR04 queue length, second NodeMCU | HW | P2 | FR-H1 | 4.5 h | Only if ahead of schedule |
| F.13 | Register `node-door-1` through the admin page and flash its token | ENG | P1 | FR-U3 | 20 min | Token works; `device_registered` is in the audit log |
| F.14 | End-to-end latency measurement: packet sent to radar update | ENG | P1 | TR-1 | 30 min | Under 2 s recorded over 20 packets |

**Gate F (PRD M7):** MEASURED counts on the radar; unplug test passes. If behind, use the replay file and cut Tiers 2 and 3.

---

## Phase G: Analytics and phones (PRD M5 and M6)

**Goal:** After-event report renders; three phones join with consent; every privacy rule has a test.

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| G.1 | `analytics/metrics.py`: attendance, peak 5-minute arrival window, average and peak occupancy per zone, **peak queue**, time in set A | ENG | P1 | FR-E1 | 1 h | Matches a hand-worked recorded session |
| G.2 | `GET /analytics/{event_id}` with `?compare=<event_id>` | ENG | P1 | FR-E1, FR-E2 | 30 min | Metrics carry provenance labels |
| G.3 | `analytics/report.py` and `GET /analytics/{event_id}/csv`: one-page report data and CSV of **readings and zone state** | ENG | P1 | FR-E3 | 45 min | Report data in under 5 s; both CSVs stream |
| G.4 | Analytics page: `AttendanceChart`, peak window, queue trend, `ReportView` (server-rendered, print stylesheet) | FE | P1 | FR-E1, FR-E3 | 1 h | Renders from a recorded session |
| G.5 | Two-event comparison view (first analytics item to cut) | FE | P1 | FR-E2 | 45 min | Two sessions side by side |
| G.6 | Report carries legend, provenance labels and an assumptions-and-limits box | FE | P1 | FR-E3, U7 | 20 min | Present in the printed and exported report |
| G.7 | Participant endpoints: `GET /join/validate`, `POST /participants` (consent required), `POST /participants/heartbeat`, `DELETE /participants/me`, `POST /participants/shake` | ENG | P1 | FR-P2, FR-P3, FR-P6 | 1.5 h | Join without consent is rejected |
| G.8 | Join token (`POST /join-tokens`): HMAC-signed, venue and event scoped, 15-minute default; QR on the admin page | ENG | P1 | FR-P1 | 45 min | QR opens `/join/[token]` over HTTPS |
| G.9 | Phone page: consent tick, `watchPosition`, `@turf/boolean-point-in-polygon` on the device; only `{ zone_id, accuracy_m, mode }` is sent | FE | P1 | FR-P2, FR-P3 | 1 h | Network log shows no latitude or longitude |
| G.10 | Manual zone-pick fallback (SIMULATED) when GPS is denied, unavailable or too imprecise | FE | P1 | FR-P4 | 30 min | Works with GPS off |
| G.11 | Optional shake button (`DeviceMotionEvent`, iOS permission from a user gesture), labelled a simulated demo event | FE | P2 | FR-P6 | 30 min | Never described as a pressure measurement |
| G.12 | HTTPS tunnel (Cloudflare Tunnel or ngrok) for phones, including the API URL | ENG | P1 | TR-7 | 30 min | A phone gets the location prompt |
| G.13 | Three phones appear on the radar with the right particle colour and badge | ALL | P1 | FR-P5 | 20 min | Three anonymous particles shown |
| G.14 | **Join token tests:** token for venue A refused for venue B; token for event A refused for event B; expired token refused; tampered signature refused; join token cannot call operator endpoints | ENG | P1 | FR-P1 | 45 min | One test per case, all green |
| G.15 | **Participant session lifecycle:** `expires_at` = joined + 4 h (configurable); scheduled cleanup; leave deletes immediately; silent heartbeat removes the particle | ENG | P1 | FR-P7 | 1 h | With an injected clock: heartbeat after expiry is refused; leave removes row and particle; cleanup removes expired rows |
| G.16 | **GPS accuracy gate on the phone:** do not place when accuracy is worse than min(configured limit, zone size); default limit 30 m; show "location too imprecise, choose your zone" | FE | P1 | FR-P4 | 45 min | 12.5 m is placed; 45 m is not; worse-than-zone-size is not; limit is configurable; no heartbeat sent for rejected fixes |
| G.17 | **Accuracy note and labels:** radar tooltip "GPS, accuracy about X m" with ESTIMATED badge; count labelled "opted-in phones", never "people in the venue"; manual and shake shown SIMULATED | FE | P1 | FR-P5 | 30 min | Tooltip and label strings verified by test |
| G.18 | **Heartbeat throttle and cleanup:** at most once per 3 s, only on zone change or a 10 s keep-alive; `pagehide` calls `DELETE /participants/me` | FE | P1 | FR-P7, TRD 7.1 | 30 min | Unit test on send timing; closing the tab ends the session |
| G.19 | **Privacy tests:** schemas reject `lat`, `lng` and any extra field; logs contain no coordinates; heartbeat has only `zone_id`, `accuracy_m`, `mode` | ENG | P1 | FR-P3, TR-7 | 30 min | Extra-field request gets 422; log scan clean |
| G.20 | **Consent gating test:** nothing starts (no `watchPosition`, no `POST /participants`) before the explicit tick | FE | P1 | FR-P2 | 20 min | Vitest passes |
| G.21 | Browser check on iOS Safari and Android Chrome for the phone page | ALL | P1 | NFR | 30 min | Join, consent, manual zone and leave work on both |

**Gate G (PRD M5 and M6):** report renders from a recorded session; three phones join; privacy, token and expiry tests green.

---

## Phase H: AI layer (PRD M9, optional, cut first)

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| H.1 | Synthetic training data from the simulator, labelled synthetic | SCI | P2 | FR-AI1 | 45 min | Dataset file with the label |
| H.2 | `ai/forecast.py`: Ridge or gradient boosting vs last-trend baseline; rolling MAE for both | SCI | P2 | FR-AI1 | 1.5 h | Rolling error comparison works |
| H.3 | If the forecast does not beat the baseline, show the baseline and say so | SCI | P2 | FR-AI1 | 30 min | UI text matches the rule |
| H.4 | `ai/explainer.py`: template first, optional LLM; only anonymous zone-level numbers sent; output rejected if it contains numbers not in the input | SCI | P2 | FR-AI2, FR-AI4 | 1 h | Template works with the LLM off |
| H.5 | `ExplainerCard` showing text and its source | FE | P2 | FR-AI2 | 30 min | Card renders both modes |
| H.6 | Guardrail tests: AI cannot change readings, thresholds, sets, staffing or plan results; app works with AI off | ENG | P2 | FR-AI3 | 30 min | Tests pass |

**Gate H:** baseline always beside the forecast; turning AI off breaks nothing.

---

## Phase S: Stretch (P2)

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| S.1 | Venue layout editor (react-konva or SVG drag handles); JSON editing stays the P0 path | FE | P2 | PRD 4 | 3 h | Dragging a zone updates the config and passes validation |
| S.2 | MapLibre geo overlay for the supervisor view | FE | P2 | TRD 7.5 | 2 h | Zone polygons shown over a map; radar unchanged |
| S.3 | Audit feed through Supabase Realtime | ENG | P2 | ARCH 6 | 1 h | New audit rows appear without refresh |

---

## Phase I: Freeze and rehearse (PRD M8)

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| I.1 | Record `replay/s2-entry-surge.json` (by the 50% checkpoint) | ENG | P0 | TR-6, G7 | 30 min | Replay plays offline with a visible REPLAY badge |
| I.2 | Write the 15 named scenario tests (section 15) | ENG | P0 | TRD 10.1 | 1.5 h | All pass |
| I.3 | Playwright flows (TRD 10.3): login, load venue, start S2, see attention marker; evaluate plan, approve, see audit entry; open `/join/[token]`, consent, manual zone, see participant; kill API, see "reconnecting" and grey zones | FE | P0 | G7, TRD 10.3 | 1.5 h | All four flows pass locally and in CI |
| I.4 | Feature freeze (at 75% of time) | ALL | P0 | PDF U5 | 5 min | No new features after this point |
| I.5 | Offline test: Supabase off, internet off; replay and simulator run | ENG | P0 | TR-6, G7 | 30 min | Full demo works |
| I.6 | Screenshots of each screen as backup | FE | P0 | G7 | 20 min | Folder ready |
| I.7 | Demo script and timing (PDF section 12) | SCI | P0 | G7 | 45 min | Script fits 5 minutes |
| I.8 | Pitch slides including "What SAJAK never does" | SCI | P0 | U7 | 1 h | Deck ready |
| I.9 | Q&A drill with PDF section 15 | ALL | P0 | G7 | 45 min | Every answer given without notes |
| I.10 | Two full demo runs in a row, online and offline | ALL | P0 | G7 | 30 min | Both complete with no restarts |
| I.11 | Usability check with 3 people: name the busiest zone and the growing queue | ALL | P1 | G1 | 30 min | Each person succeeds in under 5 s |
| I.12 | Performance budget run: TR-1 under 2 s, TR-2 30+ fps, TR-3 under 1 s, frame under 10 KB, state under 20 KB, tick under 20 ms | ENG | P0 | TR-1, TR-2, TR-3 | 45 min | Numbers recorded in the Decision log |
| I.13 | Labelling coverage walkthrough: every displayed value on every screen shows source and age | ALL | P0 | G6, FR-M7 | 30 min | Checklist signed per screen |
| I.14 | Traceability sweep: every FR in section 16 has a passing test or a recorded manual check | ALL | P0 | PRD 11 | 45 min | Verified column filled |

**Gate I (PRD M8):** two clean runs, online and offline; traceability sweep complete.

---

## Upgrade tasks (U1-U7): evidence and polish

Rank by score gained per hour: **U5, U3, U4, U7**, then U1, then U2, then U6. Cut U2, then U6 first. Priorities here come from the PDF, not the PRD.

| ID | Task | Owner | Pri | Req | Effort | Done when |
|----|------|-------|-----|-----|--------|-----------|
| U5 | **Vertical slice and checkpoints.** Build Entrance queue end to end first (input, engine, radar, queue panel, report). Go / no-go at 25%, 50%, 75%; freeze at 75%; replay by 50% | ALL | P0 | PDF U5 | n/a | Checkpoint table (section 18) filled in |
| U3 | **Guided storyline "Registration Rush":** calm baseline, surge, queue and attention marker, planner suggests +2 staff, operator approves (log only), twin shows time to clear before vs after, one-click report, scrubbable replay | ALL | P0 | PDF U3 | 3 h | Demo completes in 4 minutes without switching tabs |
| U4 | **Auto event report:** one page with attendance, peak arrival window, average and peak occupancy, peak queue, time in set A, provenance labels, assumptions-and-limits box, CSV | ENG + FE | P0 | PDF U4, FR-E3 | 2.5 h | Generates in under 5 s; every number labelled |
| U7 | **Safety framing:** legend and limits line on every report, screen and slide | FE + SCI | P0 | PDF U7 | 30 min | Present on all outputs |
| U1 | **Real baseline:** time one real queue 20 to 30 minutes plus 3 to 5 short conversations (PDF Appendix C.1) | SCI | P1 | PDF U1 | 2.5 h | One slide "what we measured"; numbers feed S5 |
| U2 | **Close the loop:** measured doorway throughput as door capacity; same surge physically and in the twin; counter accuracy over 40 passes per direction | HW + ENG | P1 | PDF U2 | 3.5 h | Sim-vs-measured table with honest error |
| U6 | **Validation pack:** lean model, bill of materials, break-even, competitor table, free pilot offer | SCI | P1 | PDF U6 | 3.5 h | BOM filled; at least 3 organiser conversations summarised; competitor table sourced and dated |

---

## 13. Reference: role matrix and audit actions

Owner includes everything operator can do (decision D6).

| Endpoint or action | Owner | Operator | Viewer | Notes |
|--------------------|-------|----------|--------|-------|
| Read: venues, state, queue, analytics, CSV, audit log, WebSocket subscribe | yes | yes | yes | Members only |
| `POST /venues` | yes | no | no | Audited `venue_created` |
| `PUT /venues/{id}` | yes | yes | no | Audited `venue_updated` |
| `POST /events`, `POST /events/{id}/end` | yes | yes | no | Scenario start audited |
| `POST /sim/{id}/control`, `/capacity`, WebSocket `sim.*` | yes | yes | no | `scenario_started`; `capacity_changed` (proposed, D8) |
| `POST /plans/evaluate`, `/plans/approve` | yes | yes | no | Approve audited `plan_approved_for_review` |
| `POST /devices` | yes | no | no | Audited `device_registered` |
| `POST /join-tokens` | yes | yes | no | Not in the FR-U3 audit list |
| `POST /hw/reading` | device token only | | | Bound to its own `device_id` and `conn_id` |
| Participant endpoints | join token or session only | | | No operator access |

| Audit action | Trigger | Required fields |
|--------------|---------|-----------------|
| `venue_created` | `POST /venues` | actor, venue, time, summary |
| `venue_updated` | `PUT /venues/{id}` | actor, venue, time, changed fields |
| `device_registered` | `POST /devices` | actor, venue, device_id, conn_id, time |
| `scenario_started` | event start or control `start` with a scenario | actor, event, scenario, seed, time |
| `capacity_changed` | `POST /sim/{id}/capacity` (proposed) | actor, event, conn_id, old and new capacity |
| `plan_approved_for_review` | `POST /plans/approve` | actor, plan, result id, time |

## 14. Assumptions register

All values are configurable, labelled ASSUMPTION, and not safety limits.

| Item | Value | Used in | Source | Confirmed |
|------|-------|---------|--------|-----------|
| I1 growth | 3 consecutive 10 s windows | Indicators | PRD FR-A1 | `[ ]` |
| I2 density | >= 70% of reference density | Indicators | PRD FR-A1 | `[ ]` |
| I3 imbalance | arrivals / departures > 1.2 over 30 s | Indicators | PRD FR-A1 | `[ ]` |
| I4 queue | > configured length per connection | Indicators | PRD FR-A1 | `[ ]` |
| Rising arrival rate | trend up over 3 windows (10 s each) | Queue flag | PRD FR-Q2 | `[ ]` |
| Attention clear time | 20 s | Hysteresis | PRD FR-A2 | `[ ]` |
| Stale data limit | 5 s | Set U | PRD FR-M8 | `[ ]` |
| Device silent limit | 5 s silent, grey within 10 s | Hardware | PRD FR-H4 | `[ ]` |
| Free speed | about 1.3 m/s | Simulator | TRD 4.4 | `[ ]` |
| Jam density | 5.0 people per m2 default per zone | Simulator | TRD schema | `[ ]` |
| Door 1 / Door 2 capacity | 1.2 / 0.8 people per second (replace with measured value in U2) | Venue JSON | PDF section 7 | `[ ]` |
| Exit A / Exit B capacity | 1.5 people per second each | Venue JSON | PDF section 7 | `[ ]` |
| Tick rates | 100 ms step, 5 Hz frames, 1 Hz state | Runtime | TRD 4.1 | `[ ]` |
| Sim speed options | 0.5x, 1x, 2x, 5x, 10x | Controls | proposed | `[ ]` |
| GPS accuracy limit | 30 m, or the zone size if smaller | Phone | PRD FR-P4 | `[ ]` |
| Heartbeat | at most every 3 s; keep-alive every 10 s | Phone | TRD 7.1 | `[ ]` |
| Join token expiry | 15 minutes | Security | TRD 8 | `[ ]` |
| Participant session expiry | 4 hours | Privacy | PRD FR-P7 | `[ ]` |
| Replay peak window | 5 minutes | Analytics | PRD FR-E1 | `[ ]` |
| Zone areas and reference densities | to be set | Venue JSON | ENG + SCI | `[ ]` |

## 15. The 15 named scenario tests (task I.2)

| # | Test | Status |
|---|------|--------|
| 1 | Balanced venue | `[ ]` |
| 2 | Entry surge | `[ ]` |
| 3 | Slow exit | `[ ]` |
| 4 | Blocked connection | `[ ]` |
| 5 | Zero capacity | `[ ]` |
| 6 | Sensor offline | `[ ]` |
| 7 | Stale data | `[ ]` |
| 8 | Duplicate packet | `[ ]` |
| 9 | Replayed packet | `[ ]` |
| 10 | Plan improves one zone but harms another | `[ ]` |
| 11 | Partition edge cases | `[ ]` |
| 12 | Queue with service above arrivals | `[ ]` |
| 13 | Phone join without consent (rejected) | `[ ]` |
| 14 | AI unavailable | `[ ]` |
| 15 | Recovery after reconnect | `[ ]` |

## 16. Requirement traceability (generated from the Req column)

| Requirement | Tasks | Verified |
|-------------|-------|----------|
| FR-V1 | 0.10, A.1, A.2 | `[ ]` |
| FR-V2 | 0.16, A.2, C.19, D.23 | `[ ]` |
| FR-V3 | A.18, C.19, D.23 | `[ ]` |
| FR-V4 | 0.10, 0.17 | `[ ]` |
| FR-M1 | A.21, D.17 | `[ ]` |
| FR-M2 | A.4, A.5, A.12, A.14, A.21, B.9, C.7, D.17, D.20 | `[ ]` |
| FR-M3 | A.5, D.6, D.14 | `[ ]` |
| FR-M4 | A.5, D.8 | `[ ]` |
| FR-M5 | D.18 | `[ ]` |
| FR-M6 | C.13, D.12, F.5 | `[ ]` |
| FR-M7 | 0.13, A.13, D.11, D.12, D.13, I.13 | `[ ]` |
| FR-M8 | A.10, D.3, D.7, F.7 | `[ ]` |
| FR-M9 | A.22, C.21, E.10 | `[ ]` |
| FR-A1 | 0.14, A.7, A.15, A.17 | `[ ]` |
| FR-A2 | A.8, A.15 | `[ ]` |
| FR-A3 | D.10, D.19 | `[ ]` |
| FR-A4 | D.21 | `[ ]` |
| FR-Q1 | A.6, A.14, C.7, E.6 | `[ ]` |
| FR-Q2 | A.19, E.13 | `[ ]` |
| FR-Q3 | A.20, E.14 | `[ ]` |
| FR-S1 | B.1, B.3, B.4, B.5, B.10 | `[ ]` |
| FR-S2 | B.6, B.7, B.8, E.5 | `[ ]` |
| FR-S3 | B.12, B.13, C.16, E.15, E.16 | `[ ]` |
| FR-S4 | B.2, B.9, B.14, B.15, C.15, C.24, D.24, E.17 | `[ ]` |
| FR-S5 | B.16, D.9 | `[ ]` |
| FR-C1 | E.1, E.7 | `[ ]` |
| FR-C2 | A.9, E.1, E.7 | `[ ]` |
| FR-C3 | E.2, E.7, E.11 | `[ ]` |
| FR-C4 | C.26, E.3, E.4, E.9 | `[ ]` |
| FR-R1 | A.11, A.14, E.8 | `[ ]` |
| FR-R2 | A.23, E.18 | `[ ]` |
| FR-R3 | E.19, E.20 | `[ ]` |
| FR-E1 | G.1, G.2, G.4 | `[ ]` |
| FR-E2 | G.2, G.5 | `[ ]` |
| FR-E3 | G.3, G.4, G.6, U4 | `[ ]` |
| FR-P1 | G.8, G.14 | `[ ]` |
| FR-P2 | G.7, G.9, G.20 | `[ ]` |
| FR-P3 | G.7, G.9, G.19 | `[ ]` |
| FR-P4 | G.10, G.16 | `[ ]` |
| FR-P5 | G.13, G.17 | `[ ]` |
| FR-P6 | G.7, G.11 | `[ ]` |
| FR-P7 | G.15, G.18 | `[ ]` |
| FR-H1 | C.5, C.20, F.1, F.2, F.3, F.4, F.8, F.10, F.11, F.12 | `[ ]` |
| FR-H2 | C.2, C.3, F.9 | `[ ]` |
| FR-H3 | C.4, F.6 | `[ ]` |
| FR-H4 | F.7 | `[ ]` |
| FR-AI1 | H.1, H.2, H.3 | `[ ]` |
| FR-AI2 | H.4, H.5 | `[ ]` |
| FR-AI3 | E.4, H.6 | `[ ]` |
| FR-AI4 | H.4 | `[ ]` |
| FR-U1 | 0.16, 0.17, 0.18, C.6, C.12, C.17 | `[ ]` |
| FR-U2 | C.10, C.17, C.25, D.16 | `[ ]` |
| FR-U3 | C.18, C.19, C.20, C.26, D.24, E.21, F.13 | `[ ]` |

## 17. Decision log

| ID | Date | Decision or conflict | Proposed resolution | Status |
|----|------|----------------------|---------------------|--------|
| D1 | | PRD FR-V3 says capacities are positive; TRD DDL allows `capacity_pps >= 0`; scenario tests need blocked and zero-capacity cases | Venue config must be > 0 on save; a live override may set 0 to model a blocked connection; DDL stays `>= 0`. Confirm | Open |
| D2 | | PDF uses `/api/...`; TRD uses `/api/v1/...` | Follow the TRD | Decided |
| D3 | | PDF lists SQLite and plain Canvas; `TECH_STACK.md` and `ARCHITECTURE.md` choose Supabase, Next.js and Pixi | Follow the latter two | Decided |
| D4 | | TRD API has `evaluate` and `approve` but no route to create or save a plan, yet FR-R3 needs saved staff assignments | `evaluate` persists the plan and its result; `approve` references `plan_id`. Confirm or add `POST /plans` | Open |
| D5 | | PDF marks hardware Tier 1 and the planner as must-build; PRD marks them P1 | PRD priorities win (section 2.2) | Decided |
| D6 | | Role hierarchy not stated | owner includes operator rights; viewer is read-only | Proposed |
| D7 | | Join token expiry (TRD, 15 min) vs participant session expiry (PRD, 4 h) | Two separate values (section 14) | Decided |
| D8 | | FR-U3 lists approvals, venue edits, device registration, scenario starts | Also audit live capacity changes | Proposed |
| D9 | | PDF never cuts U3 and U4, but they rely on the planner and report (P1) | If U3 and U4 stay, promote those P1 items to must-have | Open |
| D10 | | Spike (0.9) result | Record fps and decision here | Pending |

PRD section 12 and TRD section 14 list further open questions (venue for calibration, tunnel choice, firmware HTTP vs HTTPS, Supabase cloud vs local, LLM in first demo, Nepali labels). Close each one before the task that depends on it.

## 18. Checkpoints (go / no-go)

| Checkpoint | Must be true | If missed | Result | Date |
|------------|--------------|-----------|--------|------|
| 25% of time | Engine tests pass; simulator runs S2; radar shows the queue | Drop AI layer; simplify the radar | `[ ]` | |
| 50% of time | Queue panel matches the hand example (20 vs 12); hardware Tier 1 counting or replay file recorded | Drop hardware Tiers 2 and 3; use the replay file | `[ ]` | |
| 75% of time | Planner suggestion and event report work. **Feature freeze** | Drop analytics comparison and phone page | `[ ]` | |
| 100% of time | Two full demo runs in a row, online and offline | Fall back to the replay-only demo | `[ ]` | |

## 19. Cut lines (drop in this order, from PRD 9.1 and PDF section 11)

1. Phase H (AI layer), and everything in Phase S.
2. Analytics comparison (G.5), hardware Tiers 2 and 3 (F.11, F.12).
3. Phone GPS (keep manual join), then the phone page.
4. Planner detail (E.18 to E.20); keep the queue panel and compare.

**Never drop:** engine correctness, provenance labels, the "human decides" rule, the offline replay path, role checks and audit records.

## 20. Definition of done (whole MVP)

- [ ] App boots, login works, demo venue loads, CI is green
- [ ] Venue JSON validation rejects every FR-V3 violation; editing the JSON changes the venue
- [ ] Engine tests pass (conservation, density, flow, queue, sets, staffing)
- [ ] S1 to S3 run; S2 shows the attention marker with reasons; S5 shows 20 vs 12 and +2 staff
- [ ] Start, pause, reset, speed, live capacity change and replay scrub all work
- [ ] Per-door counts, selected-zone chart, rising-arrival flag and waiting-area occupancy visible
- [ ] Every value shows source, age and certainty; stale data turns a zone grey; duplicates rejected
- [ ] Timeline shows flags, plan evaluations, approvals, source faults and scenario changes
- [ ] Viewer cannot mutate anything; audit records exist for approvals, venue edits, device registration, scenario starts
- [ ] Plan compare works; Approve only writes the audit log; staff assignments save with plans
- [ ] Join tokens are venue and event scoped; low-accuracy GPS falls back to manual; sessions expire after 4 h
- [ ] Analytics report and both CSVs export; report carries the limits box
- [ ] Hardware door 1 shows MEASURED; unplug turns the zone grey within 10 s
- [ ] Replay file and screenshots ready; two demo runs, online and offline
- [ ] "What SAJAK never does" slide included; no claim of real-world validation

## 21. Blockers log

| Date | Task ID | Blocker | Owner | Resolution | Resolved |
|------|---------|---------|-------|------------|----------|
| | | | | | |

## 22. Daily log

| Date | Who | What was done | Tasks closed | Next |
|------|-----|---------------|--------------|------|
| | | | | |

## 23. Change log

| Version | What changed |
|---------|--------------|
| v1 | First task list from the PDF phases |
| v2 | Added PRD and TRD coverage: monitoring and queue details (D.17 to D.20, A.19 to A.22, E.13, E.14, E.10), simulator and replay controls (B.11 to B.16, C.15, C.16, E.15 to E.17), venue validation (A.18, C.19, D.23), roles and audit (C.17 to C.20, C.25, C.26, D.16, E.21, 0.17), planner and participant edge cases (A.23, E.18 to E.20, G.14 to G.21), CI (0.15), repo audit (0.0, 0.2), priority reconciliation (section 2.2), requirement traceability (section 16). IDs `C.9` and old `D.16` moved to `0.16` and `0.18`; old `D.16` ID now means role-aware UI |

---

## Appendix: dependency map

```
0 Foundations ──> A Engine ──> B Simulator/Runtime ──> C API/Roles/Audit ──> D Radar ──> E Scenarios/Queue/Compare/Planner ──> I Freeze
                                                          │                                  ▲
                                                          ├──> F Hardware (needs C.5, C.20)──┤
                                                          └──> G Analytics + Phones (needs C.15, C.18) ──┘
H AI layer: after E, cut first.   S Stretch: only if ahead.
```

---

## Progress note (v3) — 5 December 2026

**Phase 0 — done**

| Task | Status | Evidence |
|------|--------|----------|
| 0.1 Monorepo skeleton | `[x]` | `apps/web`, `apps/api`, `packages/contracts`, `supabase`, `venues`, `replay`, `docs` exist |
| 0.2 Git hygiene and docs | `[x]` | `docs/` holds PRD, TRD, ARCHITECTURE, DIRECTORY_STRUCTURE, TASK; committed |
| 0.3 Root scripts and workspace | `[x]` | `package.json`, `pnpm-workspace.yaml`; `pnpm dev` starts the web app |
| 0.6 Next.js, Tailwind, shadcn-style UI | `[x]` | `pnpm build` passes; card, badge, table, button, slider, switch |
| 0.10 Demo venue JSON | `[x]` | `apps/web/lib/venue.ts`: Outside, Entrance, Main Hall, Exit A, Exit B, Registration (waiting, service point) |
| 0.11 `.env.example` | `[x]` | `apps/web/.env.example` and `apps/api/.env.example` |

**Frontend (D/E/G UI) — done against the deterministic in-browser twin**

| Task | Status | Note |
|------|--------|------|
| D.2 live store | `[x]` | zustand store in `apps/web/lib/stream/store.ts` |
| D.3 stale rule | `[x]` | zone age over 5 s marks the zone unmeasured; grey hatch |
| D.4–D.10 radar layers | `[x]` | Canvas 2D renderer (`components/radar/RadarCanvas.tsx`), same scene model as the TRD renderer; Pixi spike not run |
| D.11 HTML labels and tooltips | `[x]` | zone labels are real buttons with occupancy and indicators |
| D.12 provenance badge, age, data-source strip | `[x]` | `ProvenanceBadge`, `DataAge`, `StatusStrip`, `Legend`, `LimitsLine` |
| D.13 legend and limits line | `[x]` | present on every page |
| D.14 zone detail drawer | `[x]` | occupancy, density, arrivals, queue, indicators, sparkline |
| D.15 layout and routes | `[x]` | `/venues`, radar, queue, scenarios, planner, analytics, admin |
| D.16 role-aware UI | `[x]` | viewer disables every mutation control with a read-only note |
| D.17 door counts | `[x]` | cumulative and 30 s, direction icons, provenance badge |
| D.19 attention explanation | `[x]` | lists which indicators fired with current value vs threshold |
| D.20 integrity banner | `[x]` | visible when the conservation check fails |
| D.21 wording lint | `[ ]` | test not written yet |
| D.23 venue JSON editor | `[x]` | validation with field errors; a saved venue changes the radar |
| D.24 device registration, join token | `[x]` | token shown once; join link and copy; audit entries |
| E.1–E.3 plan evaluate, label, approve-log-only | `[x]` | analytic projection, "scenario for review under stated assumptions", approve writes one audit record |
| E.6 queue panel | `[x]` | 20 vs 12 shows +8 per minute, wait and clear |
| E.7 compare panel | `[x]` | split slider, projected load vs capacity, newly flagged and relieved |
| E.8 planner panel | `[x]` | ceil rule, suggestion for review, effect preview |
| E.9–E.13 approve, timeline, rising badge, waiting occupancy | `[x]` | |
| E.15–E.17 scenario controls, capacity sliders, replay bar | `[x]` | start, pause, reset, speed, live capacity, scrub |
| E.18 staff adjustment with queue impact | `[x]` | |
| E.20 load/save plan | `[x]` | saved plans restore splits and staff |
| E.21 audit log view | `[x]` | admin page |
| G.1–G.6 analytics, report, CSV, limits box | `[x]` | computed from the recorded session in this browser |
| G.7–G.21 phone join, consent, manual and GPS zone | `[x]` | `/join/[token]`, zone resolved on the device; no coordinates stored |

**Not built yet:** backend phases A (engine package), B (simulator runtime), C (API, stream, roles, audit
service); the live stream is currently produced by the in-browser twin. D.1 (WebSocket client), F (hardware)
and H (AI) are untouched.

---

## Progress note (v4) — Phase A, venue and engine core

Everything below runs with `cd apps/api && uv run pytest` (68 tests, green) and
`uv run ruff check app tests` (clean). The engine imports no database, network or UI module,
and that rule is itself a test (`tests/engine/test_imports.py`).

| Task | Status | Evidence |
|------|--------|----------|
| A.1 Pydantic schemas | `[x]` | `app/schemas/`: venue, reading, zone_state, plan, participant, events |
| A.2 Venue loader and graph | `[x]` | `app/venue/loader.py`, `app/venue/graph.py`, `venues/demo-venue.json` |
| A.3 State container and clone | `[x]` | `VenueState.from_venue`, `clone()` is independent (tested) |
| A.4 Conservation | `[x]` | `engine/conservation.py`; property test over random crossings |
| A.5 Occupancy, density, flow | `[x]` | `engine/flow.py`; hand-calculated cases |
| A.6 Queue maths | `[x]` | 20 vs 12 gives +8/min, wait 40 s, clear undefined |
| A.7 Indicators I1-I4 | `[x]` | truth tables, fixed order, configurable thresholds |
| A.8 Attention hysteresis | `[x]` | joins at 2, leaves only after 20 s all-clear |
| A.9 Sets | `[x]` | neighbourhood (hypothesis vs brute force), attention, U, complement, partition, plan difference |
| A.10 Unmeasured set | `[x]` | stale over 5 s, fault, or no data; never in the complement |
| A.11 Staffing rule | `[x]` | `ceil(a / s)`, table of cases |
| A.12 Tick aggregation | `[x]` | `engine/tick.py` returns zone states, A, U, queue, doors, sources, integrity |
| A.13 Provenance, age, quality | `[x]` | every `ZoneStateOut` carries all three; asserted per zone |
| A.14 Unit tests | `[x]` | conservation, flow, queue, staffing |
| A.15 Indicator, hysteresis, set tests | `[x]` | including two hypothesis properties |
| A.16 No I/O imports | `[x]` | AST test scans `app/engine/*.py` |
| A.17 Config review | `[x]` | `app/config.py`, every threshold labelled ASSUMPTION; behaviour tests prove configurability |
| A.18 Venue validation | `[x]` | one test per FR-V3 rule, each names its field; demo venue passes |
| A.19 Rising arrival flag | `[x]` | `flow.rising` + `QueuePointOut.rising` over three 10 s windows |
| A.20 Waiting-area occupancy | `[x]` | waiting zone occupancy published in the queue panel |
| A.21 Per-door directional counts | `[x]` | `DoorCountOut` with direction, totals and 30 s windows |
| A.22 Engine event records | `[x]` | flag raised/cleared, source fault/recovered, capacity change, scenario start |
| A.23 Staffing effect preview | `[x]` | 3 staff +8/min, 5 staff 0, 6 drains, capacity cap adds no gain |

**Gate A:** `uv run pytest` green; conservation holds on every property case; engine has no I/O imports.

**Backend still to come:** Phase B (simulator runtime), Phase C (FastAPI, WebSocket, roles, audit
service), then D.1 replaces the in-browser twin with the real stream.
