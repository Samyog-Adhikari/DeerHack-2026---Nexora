# SAJAK: Tech Stack

**Scope:** Software MVP. **Related docs:** `PRD.md`, `TRD.md`, `ARCHITECTURE.md`
**Rule:** pin exact versions on day one (`pnpm-lock.yaml`, `uv.lock`) and do not upgrade during the build. Versions below are intentionally not listed; use the latest stable at project start.

---

## 1. Stack at a glance

| Layer | Choice | Role in SAJAK |
|-------|--------|---------------|
| Frontend framework | **Next.js** (App Router, TypeScript) | Dashboard, phone join page, report pages |
| UI components | **shadcn/ui** (+ Tailwind CSS) | Cards, tables, tabs, sheets, forms, charts, badges |
| UI polish | **Magic UI** | Number tickers, animated lists, subtle beams and backgrounds |
| 2D visualisation (radar) | **PixiJS** via `@pixi/react` | Live particles, zone shading, flow arrows, markers |
| Charts | **shadcn Charts (Recharts)** | Sparklines, trends, analytics |
| Backend | **FastAPI** (Python 3, Uvicorn) | Ingestion, flow engine, simulator, WebSocket, plan evaluation |
| Database, auth, storage | **Supabase** (Postgres, Auth, Storage) | Persistence, operator login, row-level security, replay files |
| User location | **Browser Geolocation API** (JavaScript) | Optional GPS zone placement from the phone |
| Maths | **NumPy** | Vectorised particle and engine maths |
| Optional AI | scikit-learn, LLM API | Forecast vs baseline, explainer with template fallback |

---

## 2. Frontend

### 2.1 Core
| Package | Use |
|---------|-----|
| `next`, `react`, `typescript` | App framework |
| `tailwindcss` | Styling (required by shadcn and Magic UI) |
| `shadcn` CLI | Adds components into `components/ui` (you own the code) |
| `motion` (Framer Motion) | Animations used by Magic UI |
| `lucide-react` | Icons |
| `zustand` | Live stream state (zones, particles, status) |
| `@tanstack/react-query` | REST data (venues, events, plans, analytics) |
| `zod` + `react-hook-form` | Forms and validation (venue config, plan inputs) |
| `openapi-typescript` | Generates TS types from the FastAPI OpenAPI schema |
| `@supabase/supabase-js`, `@supabase/ssr` | Auth session and read queries |
| `qrcode.react` | QR code for the join link |
| `date-fns` | Time formatting |
| `sonner` | Toasts |

### 2.2 shadcn/ui components to install
`button`, `card`, `badge`, `tabs`, `table`, `dialog`, `sheet`, `drawer`, `tooltip`, `select`, `slider`, `switch`, `separator`, `skeleton`, `alert`, `sidebar`, `form`, `input`, `chart`, `progress`, `scroll-area`, `sonner`, `command` (optional).

Mapping:
| UI need | Component |
|---------|-----------|
| Provenance labels (MEASURED / ESTIMATED / SIMULATED / ASSUMPTION) | `badge` variants |
| Zone detail | `sheet` or `drawer` |
| Plan split and capacity controls | `slider` |
| Trends and sparklines | `chart` (Recharts) |
| Planner and queue tables | `table` |
| Navigation | `sidebar` |
| Scenario and event pickers | `select`, `tabs` |

### 2.3 Magic UI: use sparingly
Magic UI is a copy-paste component library (Tailwind + Motion) installed through the shadcn CLI. Use it for polish on non-critical surfaces.

| Magic UI component | Where to use | Where NOT to use |
|--------------------|--------------|------------------|
| Number Ticker | Occupancy, attendance and queue totals | Anywhere that implies alarm |
| Animated List | Event timeline | Radar overlays |
| Animated Beam | System-status page: sensor to API to dashboard link | Safety-critical status |
| Border Beam / Magic Card | Summary cards, report header | Attention markers |
| Dot Pattern / Grid Pattern | Page and radar background (subtle) | Behind data that must stay readable |
| Blur Fade | Page and card entrance | Live-updating values |
| Shimmer Button | Primary actions such as "Run scenario" | "Approve for review" (keep plain and serious) |

Rule: attention and unmeasured states use static, high-contrast styling (amber ring plus icon, grey hatch plus text). No flashing or siren-like animation.

### 2.4 Project structure (web)
```
apps/web/
  app/
    (auth)/login/
    (app)/venues/[venueId]/
      page.tsx            # Radar
      queue/page.tsx
      scenarios/page.tsx
      planner/page.tsx
      analytics/[eventId]/page.tsx
      admin/page.tsx
    join/[token]/page.tsx # Phone page
  components/
    ui/                   # shadcn
    magicui/              # Magic UI
    radar/                # Pixi radar, layers, legend
    panels/               # queue, compare, planner, timeline
  lib/
    stream/               # WebSocket client + zustand store
    api/                  # generated types + fetch client
    geo/                  # geolocation + point-in-polygon
    supabase/             # browser and server clients
```

---

## 3. 2D visualisation: decision

### 3.1 Requirement
A live radar with up to about 500 moving particles (target 30+ fps), zone shading by density, flow arrows, attention and unmeasured overlays, hover and click on zones, and a legend. Plus charts for trends.

### 3.2 Options compared
| Option | Strengths | Weaknesses | Verdict |
|--------|-----------|------------|---------|
| **PixiJS (WebGL 2D)** with `@pixi/react` | GPU rendering, thousands of sprites at 60 fps, layered scene, built-in interaction, filters (glow), Canvas fallback | Imperative API, learning curve | **Chosen for the radar** |
| Plain Canvas 2D | Simplest, no dependency, fine up to about 1,000 to 2,000 simple dots | Manual hit testing and layers | **Fallback and day-one spike** |
| react-konva | Retained-mode scene graph, easy drag and hit testing | Slower with many animated nodes | Good for a layout editor (P2) |
| D3 + SVG | Excellent for charts and axes | SVG slows past about 500 animated nodes | Not for the radar; Recharts covers charts |
| deck.gl / MapLibre | Geographic layers | Heavy, geo-focused | Optional geo overlay only (stretch) |
| Three.js | Powerful | 3D is unnecessary here | Rejected |

### 3.3 Decision
- **Radar:** PixiJS v8 with `@pixi/react`, loaded client-side only (`dynamic(..., { ssr: false })`).
- **Trends and analytics:** shadcn Charts (Recharts).
- **Optional geo overlay (stretch):** MapLibre GL JS to show the venue polygon over a map for the GPS view. The core radar is a schematic, not a map.
- **Venue layout editor (P2):** react-konva or simple SVG drag handles. P0 path is JSON editing.

### 3.4 Day-one spike (2 hours)
Render 500 interpolated particles in Pixi at 5 Hz server updates. Pass: 30+ fps on a mid-range laptop. If it fails, fall back to plain Canvas 2D with the same scene model.

### 3.5 Radar layers (bottom to top)
1. Background (dot grid, optional map).
2. Zone polygons shaded by density (colour-blind safe sequential scale).
3. Unmeasured overlay (grey hatch texture) and zone borders.
4. Flow arrows on connections (width by flow).
5. Particles (colour by source: SIMULATED, MEASURED-driven, phone ESTIMATED).
6. Attention markers (amber ring plus icon).
7. HTML overlay for labels, tooltips and badges (accessible text).

---

## 4. Backend

### 4.1 Core
| Package | Use |
|---------|-----|
| `fastapi`, `uvicorn[standard]` | API and WebSocket server |
| `pydantic` (v2), `pydantic-settings` | Schemas and config |
| `numpy` | Particle and engine maths |
| `supabase` (supabase-py) | Server-side writes and reads (service role key, server only) |
| `pyjwt` | Verify Supabase JWTs |
| `orjson` | Fast JSON for WebSocket frames |
| `structlog` (or standard logging) | Structured logs |
| `httpx` | Outbound calls (LLM, health checks) |

### 4.2 Optional AI
| Package | Use |
|---------|-----|
| `scikit-learn` | Ridge or gradient-boosting forecast trained on simulator data |
| LLM API client (provider-agnostic) | Plain-language explainer; always has a template fallback |

### 4.3 Dev and quality
| Tool | Use |
|------|-----|
| `uv` | Python environment and lock file |
| `pytest`, `pytest-asyncio` | Unit and API tests |
| `hypothesis` | Property tests (conservation, partition disjointness) |
| `ruff` | Lint and format |
| `mypy` (optional) | Type checks |

### 4.4 Project structure (api)
```
apps/api/
  app/
    main.py
    config.py
    auth/            # JWT verify, device tokens, join tokens
    ingest/          # hardware and phone endpoints, validation
    engine/          # flow, indicators, sets, queue, staffing, plan_eval
    sim/             # particles, graph, scenarios, replay
    stream/          # WebSocket hub
    store/           # Supabase persistence, in-memory fallback
    analytics/       # metrics, report
    ai/              # forecast, explainer (optional)
    schemas/         # Pydantic models (source of OpenAPI)
  tests/
```

---

## 5. Supabase

| Feature | Use in SAJAK |
|---------|--------------|
| **Postgres** | venues, zones, connections, devices, events, readings, zone_state, plans, audit_log |
| **Auth** | Operator email login; JWT verified by FastAPI |
| **Row Level Security** | Venue-scoped read access through `venue_members` |
| **Storage** | Replay files, exported reports |
| **Realtime (optional)** | Low-volume channels such as audit_log; live particles do not go through it |
| **CLI + local stack** | Offline demo database (`supabase start`) |

The service role key lives only on the FastAPI server. The browser uses the anon key and the user's JWT.

---

## 6. User GPS (JavaScript)

| Item | Choice |
|------|--------|
| API | Browser **Geolocation API**: `navigator.geolocation.watchPosition` |
| Options | `enableHighAccuracy: true`, `maximumAge: 5000`, `timeout: 10000` |
| Zone resolution | `@turf/boolean-point-in-polygon` on the phone against venue zone polygons |
| Privacy | Raw coordinates never leave the phone; only `{ zone_id, accuracy_m }` is sent |
| Requirement | **HTTPS** (secure context). `http://localhost` works, but a phone opening `http://<laptop-ip>` does not get GPS |
| Fallback | Manual zone selection (appears as SIMULATED) |
| Motion (optional) | `DeviceMotionEvent` (iOS needs a permission request from a user gesture) |

GPS is weak indoors. Treat it as a sample from opted-in phones with an accuracy note, never as a headcount.

---

## 7. Dev tooling and repo layout

| Tool | Use |
|------|-----|
| **pnpm** | JS package manager |
| **uv** | Python package manager |
| **Turborepo** or simple root scripts | Run web and api together |
| **Vitest** + Testing Library | Frontend unit tests |
| **Playwright** | End-to-end smoke test of the demo path |
| **ESLint + Prettier** | JS lint and format |
| **GitHub Actions** (optional) | Lint, tests on push |
| **Cloudflare Tunnel** or **ngrok** | HTTPS URL to a local FastAPI for phone GPS and demos |

```
sajak/
  apps/
    web/                 # Next.js
    api/                 # FastAPI
  packages/
    contracts/           # openapi.json + generated TS types
  supabase/
    migrations/          # SQL schema
    seed.sql             # demo venue
    config.toml
  venues/
    demo-venue.json
  replay/
    s2-entry-surge.json
  docs/
    PRD.md  TRD.md  ARCHITECTURE.md  TECH_STACK.md
```

---

## 8. Environment variables

**Web (`apps/web/.env.local`)**
```
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
NEXT_PUBLIC_API_URL=          # FastAPI base URL (https for phones)
NEXT_PUBLIC_WS_URL=           # wss://... for the stream
```

**API (`apps/api/.env`)**
```
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=    # server only, never exposed
SUPABASE_JWT_SECRET=          # or JWKS URL, to verify user tokens
JOIN_TOKEN_SECRET=            # signs short-lived QR join tokens
DEVICE_TOKEN_PEPPER=          # hashing device tokens
ALLOWED_ORIGINS=
LLM_API_KEY=                  # optional
SIM_SEED=42
```

---

## 9. Why this stack

| Decision | Reason |
|----------|--------|
| Next.js + shadcn + Magic UI | Fast to build a polished, consistent dashboard |
| FastAPI | One Python codebase for engine, simulator, API and optional ML; strong typing with Pydantic and automatic OpenAPI |
| Server-side simulation | Deterministic, testable, shared by all viewers, conservation checks in one place |
| Supabase | Auth, Postgres and RLS without building them; good for persistence and analytics |
| PixiJS | Smooth radar with many particles |
| Geolocation API | No install, works on any phone browser, privacy-friendly with on-device zone resolution |

### Known trade-offs
- Two languages (TypeScript and Python): mitigated by generated types from OpenAPI.
- Supabase needs internet unless run locally: mitigated by in-memory mode and the local Supabase stack.
- GPS needs HTTPS and is inaccurate indoors: mitigated by tunnel and manual fallback.
