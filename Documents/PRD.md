# SAJAK: Product Requirements Document (PRD)

**Product:** SAJAK, Smart Venue and Crowd-Flow Intelligence Platform
**Scope of this document:** Software MVP (Priority 1). Hardware appears only as one more data source.
**Status:** Draft v1.0 | 5 December 2026
**Related docs:** `TRD.md`, `ARCHITECTURE.md`, `TECH_STACK.md`

---

## 1. Overview

### 1.1 Product promise
> SAJAK helps event organisers understand, simulate and manage how people move through a venue.

### 1.2 One-paragraph description
SAJAK models a venue as connected zones and shows, in a live 2D radar, where people are accumulating, how fast it is changing, and which door, desk or exit will struggle next. It combines monitoring, queue analysis, a venue digital twin, a resource planner and event analytics on a single shared data model. Every number is labelled MEASURED, ESTIMATED or SIMULATED. SAJAK explains; trained humans decide.

### 1.3 Why now / why this matters
Venue teams usually see only a headcount. The same 500 people can be calm in a wide hall and in trouble in a narrow corridor. Headcount hides accumulation, queues and the effect of one blocked route on the whole venue.

---

## 2. Goals and non-goals

### 2.1 Goals (MVP)
| ID | Goal | Measure of success |
|----|------|--------------------|
| G1 | Show live occupancy, density, flow and queue per zone in one view | Operator can name the busiest zone and the growing queue within 5 seconds of looking |
| G2 | Make accumulation visible before any headcount limit is reached | Scenario S2 shows an attention marker before total occupancy reaches capacity |
| G3 | Let operators compare "what if" plans safely | Plan switch updates the compare panel in under 1 second |
| G4 | Support operational planning (queue and staffing) | Planner suggestion matches the hand calculation (ceil rule) |
| G5 | Give value after the event | One-click event report from any recorded session |
| G6 | Be honest about data | Every displayed value shows source, age and certainty |
| G7 | Run a reliable five-minute demo online and offline | Two consecutive full runs, with and without internet |

### 2.2 Non-goals (explicitly out of scope)
- Detecting stampedes or measuring crowd pressure.
- Sending instructions to attendees (no push, no phone colour flashing, no signage control).
- Operating gates or any physical actuator.
- Evacuation routing or "safest exit" claims.
- Camera, face or biometric tracking.
- Claiming real-world validation of the flow model or the forecast.
- Native mobile apps (phone participation is a web page).
- Multi-tenant billing and payments.

---

## 3. Users and personas

| Persona | Role | Needs | Access |
|---------|------|-------|--------|
| **Operator / Organiser** (primary) | Runs the event from a laptop or tablet | Live picture, queue growth, scenario compare, staffing suggestions, post-event report | Full dashboard, can approve plans (log only) |
| **Safety adviser / Supervisor** | Reviews and challenges decisions | Clear labelled signals, side-by-side scenarios, audit trail | Read-only dashboard, audit log |
| **Participant** (optional) | Attendee with a phone who opts in | Quick, anonymous, understandable consent | `/join` page only |
| **Venue admin / Developer** | Sets up the venue and devices | Edit venue config, register devices, load replays | Admin pages |

---

## 3.1 Core user journey: Before, During, After

1. **Before the event.** The operator creates or loads a venue (zones, areas, connection capacities, service points), checks sensor and data-source status, and runs a scenario to pre-test the layout.
2. **During the event.** The operator watches the radar and queue panel. When a zone joins the attention set, the operator opens the reason (which indicators fired), tests a distribution or staffing plan, reviews the suggestion, and approves it for review. Approval only writes the audit log.
3. **After the event.** The operator opens the Event Report: attendance, peak arrival window, average and peak occupancy, peak queue, time in attention set. They can compare with a previous event and export CSV.

---

## 4. Scope and priorities

Priority legend: **P0** must ship in MVP, **P1** should ship, **P2** stretch.

| Module | Priority | Summary |
|--------|----------|---------|
| Venue Monitor | P0 | Entry and exit counts, occupancy, density, flow, trends, sensor status, data-quality badges, attention markers |
| Radar (2D visualisation) | P0 | Moving particles, zone shading, flow arrows, attention and unmeasured overlays, legend |
| Venue Digital Twin and Simulator | P0 | Venue config, particles on a zone graph, speed-density slowdown, throughput limits, scenarios S1 to S6, replay |
| Queue Intelligence | P0 | Arrival vs service rate, queue growth, wait time, time to clear |
| Scenario Compare | P0 | Baseline vs plan, projected route load, relieved and newly flagged zones, approve (log only) |
| Set logic | P0 | Neighbourhood, attention set A, unmeasured set U, complement, partition, plan difference |
| Auth and roles | P0 | Operator login, viewer role |
| Resource Planner | P1 | Staff per service point, ceil-rule suggestion for human review |
| Event Analytics and Report | P1 | Metrics, event comparison, one-click report, CSV export |
| Phone join and GPS | P1 | QR join, consent, optional GPS zone placement, manual zone fallback |
| Hardware ingestion endpoint | P1 | Accepts NodeMCU counts; MEASURED badge |
| AI layer | P2 | Forecast vs baseline, plain-language explainer (template fallback first) |
| Venue layout editor | P2 | Visual editing of zones; JSON editing is the P0 path |

---

## 5. Functional requirements

Requirement IDs are used in tests and the traceability table (section 11).

### 5.1 Venue configuration (FR-V)
- **FR-V1** A venue is defined by zones (id, name, kind, area in m2, reference density, screen position or polygon) and connections (from, to, capacity in people per second, optional per-staff service rate, service-point flag).
- **FR-V2** Venue config is stored as JSON and in the database; changing it changes the venue with no code edits.
- **FR-V3** The config is validated on save: unique ids, connections reference existing zones, positive areas and capacities, at least one source (entrance) and one sink (exit).
- **FR-V4** A demo venue (Outside, Entrance, Main Hall, Exit A, Exit B) ships by default.

### 5.2 Monitoring (FR-M)
- **FR-M1** Show entry and exit counts per doorway with direction.
- **FR-M2** Show occupancy per zone and venue total. A conservation check runs continuously; a failure shows a visible integrity warning.
- **FR-M3** Show density per zone as people per m2 against the zone's configured reference density (ESTIMATED).
- **FR-M4** Show arrivals vs departures per connection over a 30 s window and flow arrows between zones.
- **FR-M5** Show occupancy and flow trends (sparklines and detailed chart per selected zone).
- **FR-M6** Show sensor and data-source status: link OK or fault, last-seen age, buffered-packet replay status.
- **FR-M7** Every value shows its source label (MEASURED, ESTIMATED, SIMULATED), age in seconds and a certainty note.
- **FR-M8** Data older than 5 seconds, missing or faulted places the zone in the unmeasured set U and renders it grey and hatched with the text "no information". It is never shown as safe.
- **FR-M9** Show an event timeline: flags raised, plans evaluated, approvals, source faults, scenario changes.

### 5.3 Attention logic (FR-A)
- **FR-A1** Compute indicators per zone: I1 growth (3 consecutive 10 s windows), I2 density (at least 70% of reference), I3 imbalance (arrivals / departures above 1.2 over 30 s), I4 queue (above configured length). All thresholds are configurable and labelled ASSUMPTION.
- **FR-A2** A zone joins attention set A when at least two indicators are active and leaves only after indicators stay clear for 20 s.
- **FR-A3** Selecting an attention marker shows which indicators fired and their current values.
- **FR-A4** The UI uses the words "attention region" and "not flagged". It never uses "safe", "danger zone" or "crush zone".

### 5.4 Queue Intelligence (FR-Q)
- **FR-Q1** For each service point show arrival rate, service rate, net queue growth per minute, estimated wait (queue / service rate) and, when service exceeds arrivals, time to clear.
- **FR-Q2** Flag a rising arrival rate (arrivals trend up over three windows).
- **FR-Q3** Show waiting-area occupancy for zones marked as waiting areas.

### 5.5 Simulator and Digital Twin (FR-S)
- **FR-S1** Particles move along routes on the zone graph; speed falls with density (Greenshields-type rule); connections limit throughput so queues form.
- **FR-S2** Scenarios: **S1** balanced, **S2** entry surge, **S3** slow exit, **S4** plan compare, **S5** registration queue (20 arrivals vs 12 served per minute), **S6** live hardware.
- **FR-S3** The operator can start, pause, reset and change speed of a scenario, and change a connection's capacity live (for example reduce Exit B).
- **FR-S4** Runs are deterministic given a seed. A recorded session can be replayed with a scrub bar.
- **FR-S5** All simulated particles and values carry a visible SIMULATED badge.

### 5.6 Scenario Compare (FR-C)
- **FR-C1** The operator chooses a distribution plan (for example 60/40 across Exit A and Exit B) and optionally a staffing change.
- **FR-C2** The compare panel shows baseline vs plan side by side: projected load against assumed capacity per route, newly flagged zones (A_plan minus A_baseline) and relieved zones (A_baseline minus A_plan).
- **FR-C3** Results are labelled "scenario for review under stated assumptions". Nothing is sent to attendees.
- **FR-C4** "Approve for review" writes an audit record and does nothing else.

### 5.7 Resource Planner (FR-R)
- **FR-R1** For each service point, show current staff, per-staff service rate, arrival rate and the suggested staff = ceil(arrival rate / per-staff service rate).
- **FR-R2** Suggestions are always marked "suggestion for review". The operator can adjust staff counts and see the effect on queue growth.
- **FR-R3** Staff assignments are stored with plans.

### 5.8 Event Analytics (FR-E)
- **FR-E1** Per event: attendance, peak arrival window (5 minutes), average and peak occupancy per zone, peak queue, time in attention set.
- **FR-E2** Compare two events on the same metrics.
- **FR-E3** One-click Event Report (HTML or PDF) including provenance labels and an "assumptions and limits" box. CSV export of readings and zone state.

### 5.9 Phone join and GPS (FR-P)
- **FR-P1** Participant scans a QR code to open `/join/[token]`. The token is short-lived and venue-scoped.
- **FR-P2** The page shows a plain-language consent screen. Nothing starts without an explicit tick.
- **FR-P3** After consent the phone may share location using the browser Geolocation API. The device converts the position to a zone id on the phone; raw coordinates are not sent or stored.
- **FR-P4** If GPS is denied, unavailable or too inaccurate (accuracy worse than the zone size or 30 m, configurable), the participant can pick a zone manually. They then appear as SIMULATED.
- **FR-P5** GPS-placed participants appear as ESTIMATED with an accuracy note. They represent opted-in phones only, never the whole crowd.
- **FR-P6** Optional "shake" button (DeviceMotion) creates a user-triggered SIMULATED demo event. It is never described as a pressure measurement.
- **FR-P7** Participants can leave at any time; their session is deleted after leaving or after expiry (default 4 hours).

### 5.10 Hardware ingestion (FR-H)
- **FR-H1** An authenticated endpoint accepts doorway readings (device id, sequence id, counts in and out as deltas, uptime, sensor_ok).
- **FR-H2** Duplicate, malformed or out-of-range packets are rejected and logged.
- **FR-H3** Accepted readings are tagged MEASURED and drive the matching connection's counts in scenario S6.
- **FR-H4** If the device stops reporting for over 5 seconds, its zone turns grey (set U) within 10 seconds.

### 5.11 AI layer, optional (FR-AI)
- **FR-AI1** A short-term occupancy forecast is always displayed beside a simple last-trend baseline. If it does not beat the baseline, the baseline is shown and a note says so.
- **FR-AI2** A plain-language explainer turns engine numbers into one paragraph. Numbers come only from the engine. A fixed template is used when the LLM is unavailable.
- **FR-AI3** AI cannot change any reading, threshold, set membership, staffing suggestion or plan result, and cannot approve anything.
- **FR-AI4** Only anonymous zone-level numbers are ever sent to an external model.

### 5.12 Auth, roles and audit (FR-U)
- **FR-U1** Operators sign in with Supabase Auth. Roles: owner, operator, viewer.
- **FR-U2** Viewers are read-only. Only owner and operator can run scenarios, edit venues and approve plans.
- **FR-U3** Every approval, venue edit, device registration and scenario start writes an audit record with actor and time.

---

## 6. Non-functional requirements (summary)

Detailed targets are in `TRD.md`.

| Area | Requirement |
|------|-------------|
| Latency | Counter packet to radar update under 2 seconds end to end |
| Responsiveness | Radar holds 30+ fps with 500 particles on a mid-range laptop |
| Reliability | Dashboard keeps working if Supabase or the LLM is unreachable (replay and in-memory mode) |
| Privacy | No faces, no raw location storage, anonymous short-lived participant ids |
| Honesty | No UI string claims detection of stampedes or "safe" zones |
| Accessibility | Colour is never the only signal; WCAG AA contrast; keyboard reachable controls |
| Browser support | Latest Chrome, Edge, Safari and Firefox; phone page on iOS Safari and Android Chrome |
| Security | Auth on all operator endpoints; device tokens on ingestion; row-level security in Supabase |

---

## 7. Screens and information design

| Screen | Purpose | Key elements |
|--------|---------|--------------|
| **Radar (home)** | Live situational awareness | 2D venue map, particles, density shading, flow arrows, attention markers, grey hatched unmeasured zones, global legend, data-source status strip |
| **Zone detail drawer** | Explain one zone | Occupancy, density, arrivals vs departures, queue, indicators that fired, sparkline, source and age |
| **Queue** | Operational queue view | Per service point arrival vs service rate, growth, wait, time to clear |
| **Scenarios (Digital Twin)** | Run and compare | Scenario picker, run controls, capacity sliders, plan split slider, compare panel, replay scrub bar |
| **Planner** | Staffing | Table of service points, current vs suggested staff, effect preview, approve (log only) |
| **Analytics** | After the event | Charts, event comparison, report and CSV export |
| **Join (phone)** | Participation | Consent, GPS or manual zone, optional shake, leave button |
| **Admin** | Setup | Venue JSON editor, device registration, replay upload |

### 7.1 Visual language
- Status badges: `MEASURED`, `ESTIMATED`, `SIMULATED`, `ASSUMPTION` always visible and consistent.
- Attention: amber ring plus icon. Unmeasured: grey hatch plus text. Not flagged: neutral (never green "safe").
- Motion is used to show data, not to alarm. No flashing or siren-like effects on attention markers.

---

## 8. Safety and claims guardrails

**SAJAK never** detects a stampede, measures crowd pressure, tells real people where to run, flashes emergency directions, opens gates or certifies a route.

| Do not say | Say instead |
|------------|-------------|
| "Stampede detected" | "Indicators of developing congestion" |
| "Safe zone" | "Not flagged" |
| "Safest exit" | "Route-load comparison under stated assumptions" |
| "AI predicts the crush" | "Short-term estimate compared with a baseline" |

---

## 9. Release plan

| Milestone | Content | Exit criteria |
|-----------|---------|---------------|
| **M0 Foundations** | Repo, venue JSON, Supabase schema, auth shell, CI | App boots; login works; demo venue loads |
| **M1 Engine core** | Conservation, density, flow, queue, indicators, set logic, unit tests | All engine tests pass |
| **M2 Simulator + API + stream** | Particles, scenarios S1 to S3, FastAPI, WebSocket | Dashboard receives live frames |
| **M3 Radar** | Pixi radar, shading, arrows, markers, badges, legend | Every visual shows what, source, age, certainty |
| **M4 Queue + Compare + Planner** | Queue panel, plan evaluate, staffing rule, approve (log only), S4 and S5 | Hand examples match panel |
| **M5 Analytics + Report** | Stored readings, metrics, report, CSV | Report renders from a recorded session |
| **M6 Phone + GPS** | `/join`, consent, GPS to zone, manual fallback | Three phones appear |
| **M7 Hardware ingest** | Device endpoint, S6 | MEASURED counts on radar |
| **M8 Freeze** | Replay file, offline mode, two demo runs | Demo repeats online and offline |
| **M9 AI (optional)** | Forecast vs baseline, explainer | Baseline comparison shown honestly |

### 9.1 Cut lines (drop in this order)
1. M9 AI layer. 2. Analytics comparison and venue layout editor. 3. Phone GPS (keep manual join) then phone page. 4. Planner detail (keep queue panel and compare).
**Never drop:** engine correctness, provenance labels, the human-decides rule, the offline replay path.

---

## 10. Success metrics

| Metric | Target |
|--------|--------|
| Engine tests (conservation, density, flow, queue, sets, staffing) | 100% pass |
| End-to-end latency (counter to radar) | under 2 s |
| Radar frame rate (500 particles) | 30+ fps |
| Compare panel update | under 1 s |
| Demo repeatability | 2 of 2 runs, online and offline |
| Labelling coverage | 100% of displayed values carry source and age |
| Time to find busiest zone and growing queue (usability check with 3 people) | under 5 s |

---

## 11. Traceability (requirements to tests)

| Requirement | Verified by |
|-------------|-------------|
| FR-M2 | Test: conservation holds in every scenario |
| FR-M8 | Test: no update for over 5 s turns zone grey |
| FR-A1, FR-A2 | Test: indicator and hysteresis cases |
| FR-Q1 | Test: 20 arrivals vs 12 served gives +8 per minute, wait and clear time match hand values |
| FR-C2 | Test: plan difference matches a hand-worked example |
| FR-R1 | Test: ceil rule matches hand examples |
| FR-P4, FR-P5 | Test: denied GPS falls back to manual; low accuracy not placed |
| FR-H2 | Test: duplicate and malformed packets rejected and logged |
| FR-C4, FR-AI3 | Test: no code path sends data to attendees; approve only writes the audit log |
| FR-U2 | Test: viewer cannot run scenarios or approve |

---

## 12. Assumptions, risks and open questions

### Assumptions
- Demo venue values (areas, capacities, thresholds) are ASSUMPTIONS, not safety limits.
- Phone GPS is only a sample of the crowd and is unreliable indoors.
- A laptop on a local network (or phone hotspot) runs the demo; cloud services are optional.

### Risks
| Risk | Mitigation |
|------|-----------|
| Overclaiming safety | Claims table, labels, human-decides rule |
| GPS blocked without HTTPS or inaccurate indoors | HTTPS tunnel or deployed join page; manual zone fallback |
| Venue Wi-Fi or Supabase outage on stage | In-memory mode, replay file, local Supabase option |
| Scope creep | Milestones, cut lines, feature freeze |
| Radar performance | Pixi (WebGL), particle cap, server-side aggregation |

### Open questions
1. Which real venue (or college hall) will be used to calibrate zone areas?
2. Hosted demo (Vercel + hosted FastAPI) or fully local demo laptop?
3. Is the LLM explainer wanted for the first demo, or template text only?
4. Do we need Nepali language labels in the MVP?
