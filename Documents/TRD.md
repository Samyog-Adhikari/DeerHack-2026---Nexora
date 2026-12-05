# SAJAK: Technical Requirements Document (TRD)

**Scope:** Software MVP (Priority 1). **Related docs:** `PRD.md`, `ARCHITECTURE.md`, `TECH_STACK.md`
**Status:** Draft v1.0 | 5 December 2026

Requirement IDs (FR-xx) refer to `PRD.md`. Technical requirement IDs here use the prefix **TR-**.

---

## 1. Technical goals and constraints

| ID | Requirement |
|----|-------------|
| TR-1 | Counter packet to radar update in **under 2 s** end to end |
| TR-2 | Radar renders **30+ fps** with **500 particles** on a mid-range laptop |
| TR-3 | Plan evaluation returns in **under 1 s** |
| TR-4 | Engine is deterministic: same seed and inputs give the same output |
| TR-5 | Conservation invariant holds every tick in every scenario |
| TR-6 | Demo continues if Supabase, the internet or the LLM is unavailable |
| TR-7 | No raw GPS coordinates are transmitted to the server or stored |
| TR-8 | Every value on screen carries provenance, age and quality |

### 1.1 Hard constraints to design around
1. **Geolocation needs a secure context.** `navigator.geolocation` works on HTTPS and `http://localhost` only. A phone opening `http://<laptop-ip>:3000` will not get GPS. Use an HTTPS tunnel (Cloudflare Tunnel or ngrok) or a deployed join page.
2. **Mixed content.** An HTTPS join page cannot call an HTTP API. The API URL used by phones must also be HTTPS (tunnel or hosted).
3. **NodeMCU speaks plain HTTP** on the local network. The device endpoint must be reachable by LAN IP (or a public HTTPS URL if the firmware supports TLS).
4. **GPS indoors is poor.** Accuracy can be tens of metres. The product treats GPS as an ESTIMATED sample with an accuracy note and always offers manual zone selection.
5. **WebSockets need a long-lived host.** Serverless functions are not suitable for the FastAPI stream.

---

## 2. Repository layout

See `TECH_STACK.md` section 7. Summary:

```
sajak/
  apps/web        # Next.js (App Router, TypeScript)
  apps/api        # FastAPI (Python)
  packages/contracts   # openapi.json + generated TS types
  supabase/       # migrations, seed, config
  venues/         # demo-venue.json
  replay/         # recorded sessions
```

---

## 3. Frontend technical design

### 3.1 Routing (App Router)
| Route | Rendering | Notes |
|-------|-----------|-------|
| `/login` | Client | Supabase Auth |
| `/venues` | Server + client | Venue list for the user |
| `/venues/[venueId]` | Client (radar is client-only) | Radar home |
| `/venues/[venueId]/queue` | Client | Queue panel |
| `/venues/[venueId]/scenarios` | Client | Twin, compare, replay |
| `/venues/[venueId]/planner` | Client | Staffing |
| `/venues/[venueId]/analytics/[eventId]` | Server fetch + client charts | Report |
| `/venues/[venueId]/admin` | Client | Venue JSON, devices, replay upload |
| `/join/[token]` | Client | Phone page |

Route protection: Next.js middleware with `@supabase/ssr` for operator routes. `/join/[token]` is public but token-validated.

### 3.2 State management
| State | Tool | Notes |
|-------|------|-------|
| Live stream (frames, zone state, sets, queue, status) | **Zustand** store updated by the WebSocket client | Selectors per component to avoid re-renders |
| REST data (venues, events, plans, analytics) | **TanStack Query** | Cache, retries, invalidation |
| Forms | `react-hook-form` + `zod` | Venue config, plan inputs |
| Auth | Supabase session | Access token attached to REST and WS handshake |

### 3.3 WebSocket client
```ts
// lib/stream/client.ts (sketch)
type ServerMsg =
  | { t: "hello"; venue_id: string; event_id: string; server_time: string; seed: number }
  | { t: "frame"; seq: number; ts: number; p: [number, number, number, number][] } // [id, x, y, src]
  | { t: "state"; ts: number; zones: ZoneState[]; set_a: string[]; set_u: string[];
      queue: QueuePoint[]; sources: SourceStatus[]; integrity: { ok: boolean; delta: number } }
  | { t: "event"; ts: number; kind: string; message: string; details?: unknown }
  | { t: "pong" };

type ClientMsg =
  | { t: "subscribe"; event_id: string }
  | { t: "sim.control"; action: "start" | "pause" | "reset" | "speed"; scenario?: string; speed?: number }
  | { t: "sim.set_capacity"; conn_id: string; capacity_pps: number }
  | { t: "ping" };
```
- Reconnect with exponential backoff (500 ms to 10 s), resubscribe after reconnect.
- Heartbeat every 5 s; if no message for 5 s, mark all zones stale and show "reconnecting".
- Auth: access token passed in the first message or a query parameter signed for WS upgrade; server verifies the JWT before accepting `subscribe`.

### 3.4 Radar rendering (PixiJS)
| Concern | Design |
|---------|--------|
| Mount | Client-only component (`dynamic(..., { ssr: false })`) |
| Coordinates | Server sends positions in venue units (metres or normalised 0 to 1); the radar maps them with a single transform matrix to screen |
| Frame handling | Keep the last two frames; interpolate position with `alpha = (now - t0) / (t1 - t0)` each render tick for smooth 60 fps from 5 Hz data |
| Particles | One shared circle texture, `Sprite` per particle in a `ParticleContainer`; tint by source |
| Zones | `Graphics` polygons filled by density using a colour-blind safe sequential scale; re-drawn only on state change (1 Hz) |
| Unmeasured | Hatch `TilingSprite` mask over zones in set U plus text label "no information" |
| Attention | Amber ring plus icon sprite; static, no flashing |
| Arrows | Instanced line or `Graphics` arrows; width scaled by flow |
| Hit testing | Pixi events on zone polygons; open zone drawer on click; hover tooltip from HTML overlay |
| Resize | `ResizeObserver` updates renderer and transform |
| Cleanup | Destroy app, textures and ticker on unmount |
| Fallback | If WebGL is unavailable Pixi falls back to Canvas; if still too slow, use the plain Canvas 2D renderer with the same scene model |

Accessibility: labels, values and badges are real HTML in an overlay so screen readers and keyboard users can reach them; colour is never the only signal.

### 3.5 Component inventory
| Component | Library | Notes |
|-----------|---------|-------|
| `ProvenanceBadge` | shadcn `badge` | Variants: MEASURED, ESTIMATED, SIMULATED, ASSUMPTION |
| `DataAge` | custom | "0.8 s ago", turns amber then grey as age grows |
| `ZoneDrawer` | shadcn `sheet` | Indicators fired, sparkline, source |
| `QueueTable` | shadcn `table` | Arrival, service, growth, wait, clear time |
| `ComparePanel` | shadcn `card` + `tabs` | Baseline vs plan; relieved and newly flagged lists |
| `PlannerTable` | shadcn `table` + `slider` | Current vs suggested staff |
| `Timeline` | Magic UI Animated List | Event feed |
| `StatTicker` | Magic UI Number Ticker | Totals |
| `Trends` | shadcn `chart` (Recharts) | Occupancy, flows, queue |
| `ReplayBar` | shadcn `slider` | Scrub recorded sessions |
| `JoinConsent` | shadcn `card`, `switch` | Phone page |

---

## 4. Backend technical design

### 4.1 Process model
- One FastAPI process, one asyncio event loop.
- One `VenueRuntime` per active event, holding: venue config, simulator, engine state, WebSocket subscribers, persistence buffer.
- Simulator and engine run as an asyncio task at a fixed tick; ingestion handlers push into thread-safe queues consumed at the next tick (single writer to engine state avoids locks).

```python
# app/sim/runtime.py (sketch)
class VenueRuntime:
    def __init__(self, venue: Venue, event_id: str, seed: int, bus: Hub, store: Store):
        self.sim = Simulator(venue, seed)
        self.engine = Engine(venue)
        self.inbox = asyncio.Queue()      # hardware + phone inputs
        self.bus, self.store = bus, store

    async def run(self):
        dt, t = 0.1, 0.0
        while self.running:
            self._drain_inbox()                   # apply measured overrides
            crossings = self.sim.step(dt)         # particle movement, throughput limits
            self.engine.apply_flows(crossings, t)
            if tick % 2 == 0: await self.bus.send_frame(self.sim.positions())   # 5 Hz
            if tick % 10 == 0:                                                  # 1 Hz
                state = self.engine.snapshot(t)
                await self.bus.send_state(state)
                self.store.buffer(state)                                         # batched write
            await asyncio.sleep(dt / self.speed)
```

### 4.2 Flow engine (pure, no I/O)
Inputs: per-connection crossing counts per tick, measured overrides, time. Outputs: zone states and sets.

| Quantity | Computation |
|----------|-------------|
| Occupancy `N_z` | `N_z(t+dt) = N_z(t) + sum(in) - sum(out)` for every zone |
| Conservation check | `sum(N_z) - sum(N_z at t0)` must equal `entered_venue - left_venue` since `t0`; violation sets `integrity.ok = false` |
| Density | `N_z / area_z` (ESTIMATED) |
| Arrivals and departures | Rolling 30 s windows of crossings into and out of each zone |
| Imbalance ratio | `arrivals_30s / max(departures_30s, eps)` |
| Queue at a service connection | `q(t+dt) = max(0, q(t) + arrivals*dt - service*dt)` where `service = min(capacity_pps, staff*per_staff_rate)` |
| Wait estimate | `q / max(service_rate, eps)` |
| Time to clear | `q / (service_rate - arrival_rate)` when `service_rate > arrival_rate`, else undefined |
| Growth (I1) | Occupancy higher than the previous window in 3 consecutive 10 s windows |
| Density (I2) | `density >= 0.70 * reference_density` |
| Imbalance (I3) | `ratio > 1.2` over 30 s |
| Queue (I4) | `q > configured_length` |
| Attention A | `count(active indicators) >= 2`; exit requires all-clear for 20 s |
| Unmeasured U | `age > 5 s` or missing or fault |
| Complement | `Z - A - U` labelled "not flagged" |

```python
# app/engine/attention.py (sketch)
def update_attention(zone, indicators: set[str], now: float, prev: AttentionState) -> AttentionState:
    active = len(indicators) >= 2
    if active:
        return AttentionState(in_a=True, clear_since=None)
    if prev.in_a:
        clear_since = prev.clear_since or now
        return AttentionState(in_a=(now - clear_since) < 20.0, clear_since=clear_since)
    return prev
```

### 4.3 Set operations
Python `set` of zone ids, computed each second.
- `A_plan - A_baseline` (newly flagged) and `A_baseline - A_plan` (relieved).
- Partition helper `partition(particles, rule)` returns `(P1, P2)`; tests assert `P1 & P2 == set()` and `P1 | P2 == all`.
- Neighbourhood `N_r(p)`: spatial hash grid (cell size r) for O(n) neighbour queries; used for the glow layer at 1 Hz.

### 4.4 Simulator
| Aspect | Design |
|--------|--------|
| Graph | Zones as nodes, connections as directed edges with capacity (people per second) and length |
| Particle | `{id, zone, edge, s, speed, route, src}` stored in NumPy arrays for vectorised updates |
| Speed rule | `v = max(v_min, v_free * (1 - density / jam_density))`, `v_free = 1.3 m/s` default, `jam_density` per zone (config) |
| Throughput limit | Each connection has a token bucket refilled at `capacity_pps`; a particle crosses only when a token is available, otherwise it waits (queue forms) |
| Routes | Entrance to Hall to Exit A or B by weighted split (plan ratios) |
| Spawning | Poisson arrivals at source with scenario-defined rate profile |
| Determinism | `numpy.random.Generator(PCG64(seed))`; no wall-clock randomness |
| Scenarios | S1 balanced, S2 entry surge, S3 slow exit, S4 plan compare, S5 registration queue, S6 live hardware; each is a JSON rate and capacity profile over time |
| Replay | Sessions recorded as `(t, crossings, overrides)`; replay feeds the engine the same inputs |

All simulated values are tagged `SIMULATED`.

### 4.5 Plan evaluation
Two levels:
1. **Analytic (P0, instant):** project steady-state route loads: `load_route = flow_in * split_route`, `utilisation = load_route / capacity_route`. Flag routes with utilisation above 1.0 and queue-prone connections; derive `A_plan` by re-evaluating indicators I2 to I4 on the projected values.
2. **Fast-forward (P1):** clone simulator and engine state, apply the plan (split ratios, capacities, staffing), run `horizon = 120 s` at 10x without sleeping (about 1,200 steps with NumPy), and compare resulting peak queue and attention sets.

Output:
```json
{
  "route_loads": [{"conn_id":"B","baseline":0.97,"plan":0.62}],
  "newly_flagged": ["CORR"],
  "relieved": ["EXIT_B"],
  "suggested_staff": [{"service_point":"registration","needed":5,"current":3}],
  "label": "scenario for review under stated assumptions"
}
```

### 4.6 Staffing rule
`needed = ceil(arrival_rate_per_min / per_staff_rate_per_min)`; `net_growth = arrival_rate - needed_or_current * per_staff_rate`. Example: 20 per minute, 4 per staff per minute gives 5 needed; with 3 staff the queue grows by 8 per minute. Always labelled "suggestion for review".

### 4.7 Ingestion pipeline
```
request -> authenticate (device token / join token / JWT)
        -> schema validation (Pydantic)
        -> range checks (e.g. 0 <= count_in <= 50 per packet)
        -> duplicate check on (device_id, sequence_id)  [reject + log]
        -> stamp received_at (server time, never trust device time)
        -> tag provenance + quality
        -> inbox queue -> engine
        -> async persist (readings)
```
Device sequence handling: accept out-of-order within a window of 100; reject repeats; if a gap appears, mark `quality = suspect` and log. Buffered replays after link loss are accepted if sequence ids are new.

### 4.8 Analytics
Computed from `readings` and `zone_state` (or in-memory buffers for the current event).
| Metric | Method |
|--------|--------|
| Attendance | Cumulative `entries - exits` at venue boundary connections |
| Peak arrival window | Max 5-minute rolling sum of entries |
| Average and peak occupancy | Mean and max of `occupancy` per zone |
| Peak queue | Max `queue` per service point |
| Time in attention set | Sum of intervals where `in_attention = true` |
| Event comparison | Same metrics for two `event_id`s side by side |

Report: server-rendered HTML page in Next.js (print stylesheet for PDF) with provenance labels and an assumptions box; CSV export endpoint streams rows.

### 4.9 Optional AI layer
| Part | Design |
|------|--------|
| Forecast | `Ridge` or `GradientBoostingRegressor` on lag features of zone occupancy (trained on simulator output, labelled synthetic); baseline = last-trend extrapolation; rolling MAE for both; show the better and say which |
| Explainer | Prompt built only from engine numbers (JSON in, one paragraph out); output post-checked so any number appearing must exist in the input; fallback to template on error, timeout or failed check |
| Isolation | AI modules read engine output only; they cannot write to engine state, thresholds or plans |

---

## 5. Data model (Supabase Postgres)

```sql
-- Identity and access
create table venues (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  config jsonb not null,              -- validated venue JSON
  geo_polygon jsonb,                  -- optional GeoJSON for GPS
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now()
);

create table venue_members (
  venue_id uuid references venues(id) on delete cascade,
  user_id  uuid references auth.users(id) on delete cascade,
  role text not null check (role in ('owner','operator','viewer')),
  primary key (venue_id, user_id)
);

-- Venue graph (normalised copy of config for queries and RLS)
create table zones (
  venue_id uuid references venues(id) on delete cascade,
  zone_id text not null,
  name text not null,
  kind text not null check (kind in ('source','hall','queue','corridor','exit','waiting')),
  area_m2 numeric not null check (area_m2 > 0),
  reference_density numeric not null check (reference_density > 0),
  jam_density numeric not null default 5.0,
  layout jsonb not null,              -- x,y,w,h or polygon for the radar
  geo_polygon jsonb,                  -- GeoJSON polygon for GPS resolution
  primary key (venue_id, zone_id)
);

create table connections (
  venue_id uuid references venues(id) on delete cascade,
  conn_id text not null,
  from_zone text not null,
  to_zone text not null,
  capacity_pps numeric not null check (capacity_pps >= 0),
  length_m numeric not null default 1,
  per_staff_rate_pm numeric,          -- people per minute per staff member
  is_service_point boolean not null default false,
  primary key (venue_id, conn_id)
);

create table devices (
  device_id text primary key,
  venue_id uuid references venues(id) on delete cascade,
  conn_id text not null,
  token_hash text not null,           -- hash of device token
  last_seen timestamptz,
  status text not null default 'offline'
);

-- Events and data
create table events (
  id uuid primary key default gen_random_uuid(),
  venue_id uuid references venues(id) on delete cascade,
  name text not null,
  mode text not null check (mode in ('live','simulated','replay')),
  scenario text,
  seed int,
  started_at timestamptz not null default now(),
  ended_at timestamptz
);

create table readings (
  id bigint generated always as identity primary key,
  event_id uuid references events(id) on delete cascade,
  venue_id uuid not null,
  source text not null check (source in ('hardware','simulator','phone_gps','phone_manual')),
  device_id text,
  zone_id text,
  conn_id text,
  count_in int not null default 0 check (count_in >= 0),
  count_out int not null default 0 check (count_out >= 0),
  sequence_id bigint,
  measured_at timestamptz,
  received_at timestamptz not null default now(),
  provenance text not null check (provenance in ('MEASURED','ESTIMATED','SIMULATED')),
  quality text not null default 'valid' check (quality in ('valid','suspect','stale')),
  unique (device_id, sequence_id)
);
create index on readings (event_id, received_at);

create table zone_state (
  event_id uuid references events(id) on delete cascade,
  zone_id text not null,
  t timestamptz not null,
  occupancy int not null,
  density numeric,
  arrivals_30s int,
  departures_30s int,
  queue int,
  wait_est_s numeric,
  indicators text[] not null default '{}',
  in_attention boolean not null default false,
  provenance text not null,
  primary key (event_id, zone_id, t)
);

-- Participants: no coordinates stored
create table participants (
  session_id uuid primary key default gen_random_uuid(),
  event_id uuid references events(id) on delete cascade,
  consent_at timestamptz not null,
  joined_at timestamptz not null default now(),
  last_seen timestamptz not null default now(),
  zone_id text,
  accuracy_m numeric,
  mode text not null check (mode in ('gps','manual')),
  expires_at timestamptz not null
);

-- Plans, results, audit, reports
create table plans (
  id uuid primary key default gen_random_uuid(),
  venue_id uuid references venues(id) on delete cascade,
  name text not null,
  split_ratios jsonb,
  staff_assignment jsonb,
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now()
);

create table plan_results (
  id uuid primary key default gen_random_uuid(),
  plan_id uuid references plans(id) on delete cascade,
  event_id uuid references events(id) on delete set null,
  t timestamptz not null default now(),
  route_loads jsonb, newly_flagged text[], relieved text[], suggested_staff jsonb
);

create table audit_log (
  id bigint generated always as identity primary key,
  venue_id uuid references venues(id) on delete cascade,
  event_id uuid,
  ts timestamptz not null default now(),
  actor uuid,
  action text not null,               -- e.g. plan_approved_for_review
  details jsonb
);

create table event_reports (
  event_id uuid primary key references events(id) on delete cascade,
  summary jsonb not null,
  generated_at timestamptz not null default now()
);
```

### 5.1 Row Level Security (pattern)
```sql
alter table venues enable row level security;
create policy "members read venue" on venues for select
  using (exists (select 1 from venue_members m
                 where m.venue_id = venues.id and m.user_id = auth.uid()));

-- Repeat for zones, connections, events, zone_state, plans, plan_results, audit_log, event_reports
-- using a join on venue_members. Writes go through FastAPI with the service role,
-- so browser clients get select-only policies.
alter table readings enable row level security;   -- no client policies: server only
alter table participants enable row level security; -- no client policies: server only
```

### 5.2 Retention
- `participants`: delete on leave or at `expires_at` (scheduled cleanup).
- `readings` and `zone_state`: kept per event; sampled at 1 Hz (0.2 Hz for events longer than 2 hours).

---

## 6. API specification (REST, `/api/v1`)

Auth: `Authorization: Bearer <Supabase JWT>` unless stated.

| Method and path | Auth | Purpose |
|-----------------|------|---------|
| `GET /health` | none | Liveness; includes Supabase and LLM status |
| `GET /venues` | user | List venues |
| `POST /venues` | owner | Create from validated config |
| `PUT /venues/{id}` | owner/operator | Update config (validated, audited) |
| `POST /events` | operator | Start an event `{venue_id, mode, scenario, seed}` |
| `POST /events/{id}/end` | operator | End event |
| `GET /events/{id}/state` | user | Current snapshot (REST fallback to the stream) |
| `POST /sim/{event_id}/control` | operator | start, pause, reset, speed, scenario |
| `POST /sim/{event_id}/capacity` | operator | Change a connection capacity live |
| `POST /plans/evaluate` | operator | Evaluate a plan (analytic, optional fast-forward) |
| `POST /plans/approve` | operator | Write `plan_approved_for_review` to audit log only |
| `GET /queue/{event_id}` | user | Arrival, service, growth, wait, clear time |
| `GET /analytics/{event_id}` | user | Metrics; `?compare=<event_id>` |
| `GET /analytics/{event_id}/csv` | user | CSV export |
| `POST /hw/reading` | device token | Doorway counts (see contract below) |
| `POST /devices` | owner | Register device, returns token once |
| `POST /join-tokens` | operator | Create short-lived QR token for an event |
| `GET /join/validate` | join token | Returns zone polygons and consent text |
| `POST /participants` | join token | Create anonymous session after consent |
| `POST /participants/heartbeat` | session | `{zone_id, accuracy_m, mode}` |
| `DELETE /participants/me` | session | Leave and delete |
| `POST /participants/shake` | session | User-triggered SIMULATED event |
| `WS /ws` | JWT | Live stream (section 3.3) |

### 6.1 Hardware reading contract
```json
POST /api/v1/hw/reading
X-Device-Token: <secret>
{
  "device_id": "node-door-1",
  "sequence_id": 18452,
  "door_id": "door1",
  "count_in": 3,
  "count_out": 1,
  "interval_ms": 1000,
  "sensor_ok": true,
  "uptime_s": 912
}
```
Responses: `202 Accepted` with `{"quality":"valid"}`; `409` for duplicate `sequence_id`; `422` for invalid; `401` for bad token. The server stores `received_at` itself.

### 6.2 Participant heartbeat contract
```json
POST /api/v1/participants/heartbeat
Authorization: Bearer <session token>
{ "zone_id": "HALL", "accuracy_m": 12.5, "mode": "gps" }
```
No latitude or longitude fields exist in the schema. Requests containing extra coordinate fields are rejected.

### 6.3 Error format
```json
{ "error": { "code": "DUPLICATE_SEQUENCE", "message": "...", "request_id": "..." } }
```

---

## 7. GPS technical design

### 7.1 Flow
1. `/join/[token]` calls `GET /join/validate` and receives zone polygons (public venue geometry) and the consent text.
2. After consent the page requests permission and starts `navigator.geolocation.watchPosition(success, error, { enableHighAccuracy: true, maximumAge: 5000, timeout: 10000 })`.
3. On each fix `{lat, lng, accuracy}`:
   - If `accuracy > accuracyLimit` (default 30 m, or smaller than the zone's size), do not place; show "location too imprecise, choose your zone".
   - Otherwise run `booleanPointInPolygon([lng, lat], zonePolygon)` for each zone; pick the matching zone (if several, pick the one containing the point with the smallest area).
   - Send `{zone_id, accuracy_m}` at most once every 3 s and only when the zone changes or as a keep-alive every 10 s.
4. On permission denied, error or timeout: offer manual zone selection (mode `manual`, shown as SIMULATED).
5. On leave, tab close (`pagehide`) or expiry: stop `watchPosition`, call `DELETE /participants/me`.

### 7.2 Venue georeferencing
Zones carry optional `geo_polygon` (GeoJSON, WGS84). For the radar, a fixed affine transform maps the venue's local schematic coordinates to the screen; the geo polygons are used only for resolving which zone a phone is in. For an indoor demo where GPS is unusable, set `geo_polygon` to null and rely on manual selection.

### 7.3 Display rules
- GPS-placed participants: particle with ESTIMATED badge and tooltip "GPS, accuracy about X m".
- Manual or shake: SIMULATED.
- Participant count is labelled "opted-in phones", never "people in the venue".

### 7.4 Privacy requirements
- No raw coordinates in network payloads, logs, database or analytics (TR-7).
- Session ids are random, anonymous and expire (default 4 hours).
- Consent text states what is shared (zone only), for how long, and how to leave.
- Server logs must not include request bodies for participant endpoints beyond validated fields.

### 7.5 Optional geo overlay (stretch)
MapLibre GL JS shows venue polygons on a base map for the supervisor view. It is a convenience layer; the radar remains the schematic.

---

## 8. Security

| Area | Requirement |
|------|-------------|
| Operator auth | Supabase JWT verified in FastAPI (signature, expiry, audience); role resolved from `venue_members` |
| Authorisation | Role checks on every mutating endpoint; viewer is read-only |
| Device auth | Per-device secret token, stored hashed; rate limited; bound to its `device_id` and `conn_id` |
| Join tokens | HMAC-signed, venue and event scoped, expire in 15 minutes by default |
| Participant sessions | Random id, short-lived bearer token, no PII |
| CORS | Allow-list from `ALLOWED_ORIGINS` |
| Rate limiting | Per IP and per token on public endpoints (`/join/validate`, `/participants/*`, `/hw/reading`) |
| Secrets | Service role key, JWT secret and LLM key only on the API server; never in `NEXT_PUBLIC_*` |
| RLS | Enabled on all tables; browser clients select-only on venue-scoped tables |
| Input validation | Pydantic strict models; extra fields forbidden on participant and device payloads |
| Audit | Approvals, venue edits, device registration, scenario starts logged with actor |
| No-command guarantee | No code path outside the WebSocket and REST responses sends data to attendees; a test asserts no outbound push or actuator calls exist |

---

## 9. Performance and capacity

| Item | Target | How |
|------|--------|-----|
| Radar | 30+ fps, 500 particles | WebGL, one texture, interpolation from 5 Hz frames |
| Frame payload | under 10 KB per frame | Compact arrays, `orjson`, optional quantised ints |
| State payload | under 20 KB per second | Zone-level only |
| Engine tick | under 20 ms per 100 ms step | NumPy vectorisation |
| Plan evaluate (analytic) | under 200 ms | Closed-form projection |
| Plan evaluate (fast-forward) | under 1 s for 120 s horizon | 1,200 steps, cloned state |
| DB writes | batched every 5 s | Buffer `zone_state` and `readings` |
| Concurrent dashboards | 10 | Single process fan-out |

---

## 10. Testing strategy

### 10.1 Backend (pytest, hypothesis)
| Area | Tests |
|------|-------|
| Conservation | Property test: random flow sequences never break `sum(N) = boundary in - out` |
| Density and flow | Hand-calculated cases |
| Queue | 20 arrivals vs 12 served gives +8 per minute; wait and time-to-clear match hand values; below capacity the queue drains |
| Indicators and hysteresis | I1 to I4 truth tables; zone stays in A for 20 s after clear |
| Sets | Partition disjoint and union equals all; complement labelled "not flagged"; plan difference matches a worked example |
| Stale data | No update over 5 s places zone in U |
| Staffing | `ceil(a/s)` on a table of cases |
| Ingestion | Duplicate, replayed, malformed, out-of-range, bad token; buffered replay after link loss yields no double count |
| Simulator | Same seed gives identical output; throughput limit forms a queue; speed falls with density |
| Plan evaluate | Plan improves one zone but harms another produces correct relieved and newly flagged sets |
| Privacy | Participant schema rejects lat/lng; no coordinates in logs |
| Safety | No outbound attendee messaging path; approve only writes audit |
| Auth | Viewer cannot run scenarios; device token cannot post for another device |
| AI | AI off leaves everything working; explainer falls back to template; forecast shown beside baseline |

Minimum 15 named scenario tests: balanced venue, entry surge, slow exit, blocked connection, zero capacity, sensor offline, stale data, duplicate packet, replayed packet, plan helps one zone and harms another, partition edge cases, queue with service above arrivals, phone join without consent (rejected), AI unavailable, recovery after reconnect.

### 10.2 Frontend (Vitest, Testing Library)
- Stream store updates and selectors.
- Badge and label rendering (no "safe" text anywhere: lint test greps strings).
- Zone resolution `point-in-polygon` and accuracy fallback.
- Consent gating: nothing starts without consent.

### 10.3 End to end (Playwright)
- Login, load demo venue, start S2, expect an attention marker within the scenario time.
- Evaluate a plan, expect compare panel update, approve, expect an audit entry.
- Open `/join/[token]`, consent, manual zone, expect a participant on the radar.
- Kill the API link, expect "reconnecting" and zones going grey.

### 10.4 Demo repeatability
Run the full demo twice consecutively, with and without internet (Supabase offline, replay file active).

---

## 11. Observability and operations

- Structured JSON logs with `request_id`, `event_id`, `device_id`.
- `GET /health` (liveness) and `GET /status` (data sources: last seen per device, persistence mode, WS subscriber count, integrity flag).
- Status strip in the UI mirrors `/status`.
- Metrics to log: tick duration, frame size, dropped packets, DB flush lag.

---

## 12. Configuration

All thresholds and rates live in config, not code: reference densities, indicator thresholds (70%, 1.2, window lengths), stale limit (5 s), attention clear time (20 s), free speed, jam density, GPS accuracy limit, session expiry, tick rates. Defaults are labelled ASSUMPTION in the UI.

Environment variables: see `TECH_STACK.md` section 8.

---

## 13. Build order (technical)

| Step | Deliverable | Depends on |
|------|-------------|-----------|
| 1 | Monorepo, `venues/demo-venue.json`, Supabase migrations and seed, auth shell | none |
| 2 | Engine package with tests (conservation, density, flow, queue, indicators, sets, staffing) | 1 |
| 3 | Simulator with S1 to S3, deterministic seed | 2 |
| 4 | FastAPI app, WebSocket hub, in-memory persistence | 2, 3 |
| 5 | Pixi radar spike then full radar with legend and badges | 4 |
| 6 | Queue panel, plan evaluate, planner, approve (log only), S4 and S5 | 4, 5 |
| 7 | Supabase persistence adapter, event recording, replay file | 4 |
| 8 | Analytics and report, CSV | 7 |
| 9 | `/join` page, tokens, GPS and manual fallback | 4 |
| 10 | Hardware endpoint, device registration, S6 | 4 |
| 11 | Offline mode, replay, Playwright smoke, two demo runs | all |
| 12 | Optional AI layer | 2, 4 |

---

## 14. Open technical questions

1. Pixi spike result: confirm 30+ fps with 500 particles, otherwise use plain Canvas 2D.
2. Tunnel choice for the demo (Cloudflare Tunnel vs ngrok) and who runs it.
3. Does the NodeMCU firmware use plain HTTP to a LAN IP (default) or a public HTTPS URL?
4. Supabase cloud vs local CLI for the demo database.
5. Which venue geometry (real hall or a drawn demo hall) will define zone polygons for GPS?
6. LLM explainer in the first demo, or template text only?
