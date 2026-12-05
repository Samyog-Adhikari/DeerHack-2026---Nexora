# SAJAK: System Architecture

**Scope:** Software MVP. **Related docs:** `PRD.md`, `TRD.md`, `TECH_STACK.md`

---

## 1. Architecture principles

1. **One pipeline, many sources.** Hardware, simulator and phones enter the same ingestion path and differ only by provenance label.
2. **Engine is deterministic and owned.** Physics and set logic are plain Python; AI is optional and never the source of truth.
3. **Everything is labelled.** Each value carries source, age and certainty.
4. **Human decides.** No code path sends data to attendees or operates hardware. Approve writes the audit log only.
5. **Works offline.** The live demo runs from FastAPI memory plus a replay file even when Supabase or the internet is down.
6. **Privacy by design.** No faces, no stored raw coordinates, anonymous short-lived participant sessions.

---

## 2. System context

```mermaid
flowchart LR
  OP[Operator / Supervisor\nbrowser]
  PH[Participant phone\nbrowser /join]
  HW[NodeMCU doorway counter\nMEASURED]
  SIM[Venue simulator\nSIMULATED]
  subgraph SAJAK
    WEB[Next.js web app]
    API[FastAPI service\ningestion + engine + stream]
    DB[(Supabase\nPostgres + Auth + Storage)]
  end
  LLM[LLM API\noptional]
  OP -->|HTTPS + WSS| WEB
  OP -->|REST + WebSocket| API
  PH -->|HTTPS| WEB
  PH -->|zone_id + accuracy| API
  HW -->|HTTP POST JSON| API
  SIM --> API
  WEB -->|login / reads| DB
  API -->|persist / read| DB
  API -.->|anonymous zone numbers| LLM
```

---

## 3. Container view

```mermaid
flowchart TB
  subgraph Browser[Operator browser]
    UI[Next.js UI\nshadcn + Magic UI]
    RAD[Pixi radar]
    STORE[Zustand live store]
    UI --- RAD
    RAD --- STORE
  end
  subgraph Phone[Participant phone]
    JOIN[Join page\nconsent + Geolocation\nzone resolution on device]
  end
  subgraph FastAPI[FastAPI service]
    AUTH[Auth\nJWT, device + join tokens]
    ING[Ingestion\nvalidate, dedupe, provenance]
    ENG[Flow engine\nconservation, density, flow,\nqueue, indicators, sets]
    SIMR[Simulator\nparticles on zone graph]
    PLAN[Plan evaluator +\nstaffing rule]
    HUB[WebSocket hub]
    ANA[Analytics + report]
    AIL[AI layer optional]
    PERS[Persistence adapter\nSupabase or in-memory]
  end
  subgraph Supa[Supabase]
    PG[(Postgres + RLS)]
    SAUTH[Auth]
    STO[Storage]
  end
  UI -->|REST| AUTH
  STORE <-->|WSS frames + events| HUB
  JOIN -->|join / heartbeat| ING
  ING --> ENG
  SIMR --> ENG
  ENG --> HUB
  ENG --> PLAN
  ENG --> ANA
  ENG --> AIL
  ENG --> PERS
  PERS --> PG
  AUTH --> SAUTH
  ANA --> STO
  UI --> SAUTH
```

---

## 4. Components and responsibilities

| Component | Responsibility | Owns | Does NOT do |
|-----------|----------------|------|-------------|
| **Next.js web** | UI, auth session, radar rendering, forms, report pages | Presentation state | Any flow calculation |
| **Pixi radar** | Draw zones, particles, arrows, markers; interpolate frames | Scene rendering | Decide flags or thresholds |
| **Join page** | Consent, GPS, on-device zone resolution, manual fallback | Participant UX | Store raw coordinates |
| **Ingestion** | Authenticate source, validate, dedupe, tag provenance and freshness | Data contract | Interpret data |
| **Simulator** | Move particles on the zone graph, apply speed-density slowdown and throughput limits | Synthetic movement | Persist state directly |
| **Flow engine** | Occupancy, density, flows, queue, indicators, sets, attention hysteresis, conservation check | All numeric truth | Talk to the database or UI |
| **Plan evaluator** | Projected route loads, plan difference, staffing suggestion | Scenario results | Approve or send anything |
| **WebSocket hub** | Fan out frames, state and events to subscribers | Realtime delivery | Business logic |
| **Persistence adapter** | Batch writes to Supabase, in-memory fallback, replay recording | Storage boundary | Compute metrics |
| **Analytics** | Event metrics, comparison, report and CSV | After-event views | Live decisions |
| **AI layer (optional)** | Forecast beside baseline; explainer with template fallback | Text and estimates | Change any number |
| **Supabase** | Auth, Postgres, RLS, Storage | Durable data and identity | Real-time particle frames |

---

## 5. Key data flows

### 5.1 Live monitoring (simulated + hardware)

```mermaid
sequenceDiagram
  participant HW as NodeMCU
  participant ING as Ingestion
  participant SIM as Simulator
  participant ENG as Flow engine
  participant HUB as WS hub
  participant UI as Dashboard (Pixi)
  participant PERS as Persistence
  loop every 100 ms
    SIM->>ENG: particle step (positions, crossings)
  end
  HW->>ING: POST /hw/reading (deltas, sequence_id)
  ING->>ING: auth, validate, dedupe, tag MEASURED
  ING->>ENG: connection counts override (door 1)
  loop every 1 s
    ENG->>ENG: aggregate, indicators, sets, queue, conservation check
    ENG->>HUB: state (zone states, sets A and U, queue panel)
    ENG->>PERS: batch zone_state (sampled)
  end
  loop every 200 ms
    ENG->>HUB: frame (particle positions)
  end
  HUB->>UI: frame + state + events
  UI->>UI: interpolate to 60 fps, draw layers
```

### 5.2 Scenario compare and approve

```mermaid
sequenceDiagram
  participant OP as Operator
  participant UI as Dashboard
  participant API as FastAPI
  participant ENG as Engine / plan evaluator
  participant DB as Supabase
  OP->>UI: choose plan (60/40 split, +2 staff)
  UI->>API: POST /plans/evaluate
  API->>ENG: evaluate on current state clone
  ENG-->>API: route loads, newly flagged, relieved, suggested staff
  API-->>UI: results (labelled assumption-based)
  OP->>UI: Approve for review
  UI->>API: POST /plans/approve
  API->>DB: audit_log insert (nothing else)
  API-->>UI: logged
```

### 5.3 Phone join with GPS

```mermaid
sequenceDiagram
  participant PH as Phone browser
  participant WEB as Next.js /join
  participant API as FastAPI
  PH->>WEB: open QR link (HTTPS)
  WEB->>API: GET /join/validate (token)
  API-->>WEB: venue zone polygons (public geometry)
  PH->>PH: show consent, user ticks
  PH->>API: POST /participants (token, consent)
  API-->>PH: anonymous session id + expiry
  loop while sharing
    PH->>PH: Geolocation watchPosition
    PH->>PH: point-in-polygon on device
    PH->>API: heartbeat { zone_id, accuracy_m }
  end
  API->>API: place particle (ESTIMATED), expire if silent
```

### 5.4 After the event

```mermaid
sequenceDiagram
  participant OP as Operator
  participant UI as Analytics page
  participant API as FastAPI
  participant DB as Supabase
  OP->>UI: open event report
  UI->>API: GET /analytics/{event_id}
  API->>DB: read readings + zone_state
  API->>API: compute attendance, peaks, queue trend, attention time
  API-->>UI: metrics + provenance labels
  OP->>UI: export report / CSV
```

---

## 6. Realtime design

| Channel | Transport | Rate | Payload | Persisted |
|---------|-----------|------|---------|-----------|
| Particle frames | FastAPI WebSocket | 5 Hz | Compact arrays `[id, x, y, src]` | No |
| Venue state | FastAPI WebSocket | 1 Hz | Zone states, sets A and U, queue panel, data-source status | Sampled to `zone_state` |
| Events | FastAPI WebSocket | On change | Flags, faults, approvals, scenario changes | Yes (`audit_log` and event timeline) |
| Audit feed (optional) | Supabase Realtime | On insert | Audit rows for a supervisor view | Yes |

Client behaviour: reconnect with backoff, resubscribe, show a "reconnecting" status, and render stale data as unmeasured after 5 seconds without frames.

Why FastAPI WebSocket for live data: lower latency, one process owns the truth, no database round trip per frame. Supabase stays for durable storage, identity and analytics.

---

## 7. Zone state and attention logic

```mermaid
stateDiagram-v2
  [*] --> NotFlagged
  NotFlagged --> Attention: >= 2 indicators active
  Attention --> Attention: indicators active
  Attention --> Clearing: all indicators clear
  Clearing --> Attention: any indicator active again
  Clearing --> NotFlagged: clear for 20 s
  NotFlagged --> Unmeasured: no data / stale over 5 s / fault
  Attention --> Unmeasured: no data / stale over 5 s / fault
  Unmeasured --> NotFlagged: fresh data restored
```

Unmeasured is a separate set U. A zone in U is shown grey and hatched with "no information" and is never treated as safe or as not flagged.

---

## 8. Source mixing (live hardware with simulator)

Each connection has a source assignment:

| Connection | Source | Provenance on radar |
|------------|--------|---------------------|
| door 1 | `hardware:node-door-1` when online, else `simulator` | MEASURED (hardware) or SIMULATED |
| door 2 | `simulator` (or second hardware node) | SIMULATED or MEASURED |
| exits | `simulator` | SIMULATED |
| phone particles | `phone_gps` or `phone_manual` | ESTIMATED or SIMULATED |

When hardware drives door 1, downstream zones remain SIMULATED or ESTIMATED, because they depend on simulated movement. The UI shows a per-value badge so the mix is always explicit. If the hardware goes offline, door 1 reverts to the simulator with a visible banner and its zone shows as unmeasured until data returns.

---

## 9. Data architecture

```mermaid
erDiagram
  VENUES ||--o{ ZONES : has
  VENUES ||--o{ CONNECTIONS : has
  VENUES ||--o{ DEVICES : registers
  VENUES ||--o{ EVENTS : hosts
  VENUES ||--o{ VENUE_MEMBERS : grants
  EVENTS ||--o{ READINGS : records
  EVENTS ||--o{ ZONE_STATE : samples
  EVENTS ||--o{ PARTICIPANTS : joins
  EVENTS ||--o{ AUDIT_LOG : logs
  VENUES ||--o{ PLANS : stores
  PLANS ||--o{ PLAN_RESULTS : produces
  EVENTS ||--o| EVENT_REPORTS : summarises
```

Full DDL is in `TRD.md`. Principles: append-only readings and audit log, sampled `zone_state` (1 Hz, or 0.2 Hz for long events), no raw coordinates anywhere.

---

## 9.1 Access control

| Actor | Auth | Can |
|-------|------|-----|
| Owner / operator | Supabase Auth JWT | Edit venues, run scenarios, evaluate and approve plans, register devices |
| Viewer | Supabase Auth JWT | Read dashboards, analytics and audit log |
| NodeMCU | Device token (hashed in DB) | POST readings for its own device only |
| Participant | Short-lived join token, then anonymous session | Join, heartbeat, leave |
| Service role | Server only | Write persistence |

---

## 10. Deployment topologies

### 10.1 Demo laptop (recommended for the live demo)
```mermaid
flowchart LR
  subgraph Laptop
    N[Next.js :3000]
    F[FastAPI :8000]
    L[(Supabase local\noptional)]
  end
  HS[Phone hotspot / local Wi-Fi]
  NM[NodeMCU]
  PHn[Phones]
  T[Cloudflare Tunnel\nHTTPS]
  NM -->|HTTP POST| HS --> F
  PHn -->|HTTPS| T --> N
  T --> F
  N --> F
  F -.-> L
```
- NodeMCU posts to the laptop over the local network (plain HTTP is fine for the device).
- Phones use an **HTTPS tunnel** so the browser grants Geolocation.
- Supabase can be cloud or the local CLI stack; FastAPI falls back to memory if it is unreachable.

### 10.2 Hosted
| Part | Host |
|------|------|
| Next.js | Vercel (or any Node host) |
| FastAPI | A container host that supports long-lived WebSockets (Render, Railway, Fly.io) |
| Supabase | Supabase cloud |

Hosted mode cannot receive NodeMCU posts on a private network unless the device targets the public HTTPS URL.

---

## 11. Failure modes and fallbacks

| Failure | Detection | Behaviour |
|---------|-----------|-----------|
| Supabase unreachable | Write errors, health check | Persistence adapter switches to memory and local replay file; banner "not saving"; flush when back |
| WebSocket drops | Heartbeat timeout | Client reconnects; data older than 5 s shown as unmeasured |
| NodeMCU offline | No packets for 5 s | Zone turns grey (set U) within 10 s; door reverts to simulator with banner |
| Duplicate or replayed packet | Same `(device_id, sequence_id)` | Rejected and logged; no double counting |
| Conservation violation | Invariant check each tick | Integrity warning in UI; event logged; tests must prevent in normal operation |
| LLM unavailable | Timeout or error | Template explainer |
| Forecast worse than baseline | Rolling error comparison | Show baseline and say so |
| GPS denied or inaccurate | Geolocation error or accuracy over limit | Manual zone selection (SIMULATED) |
| Venue Wi-Fi fails on stage | Link status | Replay file and simulator continue offline |

---

## 12. Cross-cutting concerns

| Concern | Approach |
|---------|----------|
| **Provenance** | Every record and displayed value has `provenance`, `age_s`, `quality` |
| **Determinism** | Simulator seeded; engine pure functions of inputs; replay reproduces results |
| **Observability** | Structured logs, `/health` and `/status` endpoints, data-source status strip in the UI |
| **Security** | JWT on operator endpoints, hashed device tokens, signed short-lived join tokens, RLS, CORS allow-list, rate limits on public endpoints |
| **Privacy** | No raw coordinates stored; participants anonymous and expiring; only zone-level numbers leave to any LLM |
| **Type safety** | Pydantic schemas generate OpenAPI; `openapi-typescript` generates frontend types |

---

## 13. Architecture decisions (short ADRs)

| # | Decision | Reason | Alternative rejected |
|---|----------|--------|----------------------|
| ADR-1 | Simulate on the server | Deterministic, testable, one truth for all viewers | Client-side simulation (diverges, harder to test) |
| ADR-2 | Live stream via FastAPI WebSocket | Low latency, no DB round trip | Supabase Realtime for frames (higher volume, extra latency) |
| ADR-3 | Supabase for persistence and auth only | Fast to set up, RLS built in | Custom auth and Postgres hosting |
| ADR-4 | PixiJS for the radar | GPU rendering of many particles | SVG/D3 (slow), Three.js (unneeded 3D) |
| ADR-5 | Zone resolved on the phone | Raw location never leaves the device | Sending coordinates to the server |
| ADR-6 | In-memory fallback plus replay | Demo must survive outages | Hard dependency on cloud services |
| ADR-7 | Staffing and plan results are deterministic | Explainable, testable, human reviewable | ML-generated recommendations |
| ADR-8 | OpenAPI as the contract | One source of truth across Python and TypeScript | Hand-written duplicate types |

---

## 13.1 Module dependency rules

```
ui (Next.js)  ->  api (REST/WS only)
stream hub    ->  engine outputs
engine        ->  (no I/O; pure functions + state)
simulator     ->  engine inputs
ingest        ->  engine inputs
persistence   <-  engine outputs (async, batched)
ai            ->  reads engine outputs, never writes to engine
```

The engine has no database, network or UI imports. That keeps it unit-testable and prevents AI or UI code from altering results.
