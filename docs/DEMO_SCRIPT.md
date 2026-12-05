# SAJAK Five-Minute Demo Script (Two-Hour Demo Track)

**Audience:** Judges / reviewers  
**Setup:** Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\start-sajak.ps1` and open `http://127.0.0.1:8000/`.

## 1. The Problem (0:00 – 0:45)
- Event organizers often rely on scattered spreadsheets or delayed headcounts and cannot see where a queue is growing or how a staffing or exit-split change would affect downstream zones.
- SAJAK is a **decision-support** tool: it models connected venue zones, labels every number as `SIMULATED`, `ESTIMATED`, `MEASURED`, or `ASSUMPTION`, and leaves all decisions to trained humans.

## 2. S1 — Balanced Venue (0:45 – 1:30)
- Select **S1 · Balanced venue** (`12` people/min entering).
- Point out the live 2D radar, conservation integrity (`entered - exited = occupancy`), and `SIMULATED` badges.
- Note that no zone is flagged in the attention set (`0` attention regions).

## 3. S2 — Entry Surge (1:30 – 2:30)
- Switch to **S2 · Entry surge** (`12` people/min, surging to `60` people/min after 15 s) at `5×` or `10×` speed.
- Show how `Entrance / Registration` accumulates occupancy and joins the attention set only when at least **two** configured indicators fire (and clears only after `20 s` all-clear).
- Point to the Event Timeline showing auditable `flag_raised` events.

## 4. Queue Intelligence & Staff Planner — S5 (2:30 – 3:30)
- Switch to **S5 · Registration queue (20 vs 12)**.
- Show the **Queue intelligence** panel: `20/min` arrivals vs `12/min` service (`3` staff × `4/min` each) → `+8/min` net growth, current queue, and estimated wait. Notice **Time to clear** is hidden because `service ≤ arrivals`.
- In **Staff planner**, show deterministic `needed = ceil(20 / 4) = 5` (`+2` suggestion, clearly labelled *"Suggestion for human review"*). Drag the staff override slider to `6` (`24/min` service) to preview `-4/min` net drain and see **Time to clear** appear.

## 5. Scenario Comparison & Audit-Only Approval — S4 (3:30 – 4:15)
- In **Baseline vs. plan**, adjust the **Exit A / Exit B split** slider (e.g., `60% / 40%` or `80% / 20%`).
- Explain that `POST /api/v1/plan/evaluate` runs on a **cloned snapshot** without mutating the live simulator, showing `relieved` and `newly flagged` zone lists under stated `ASSUMPTION` capacities.
- Click **Approve for review**: show `"Logged for review; no action was sent."` and the new `plan_approved_for_review` entry in the Event Timeline.

## 6. Analytics, Offline Replay & Honest Limits (4:15 – 5:00)
- Click **Printable report** (`/api/v1/analytics/latest/report.html`) and **Export CSV** (`/api/v1/analytics/latest/readings.csv`). Highlight the provenance legend and the limits box: *"Prototype; values may be SIMULATED/ESTIMATED; assumptions are configurable; not a certified safety product."*
- Click **Load S2 replay** and **Play** to demonstrate offline `REPLAY / SIMULATED` playback from `replay/s2-entry-surge.json`.
- Optionally open `/join/` on a second tab to show consent-gated manual zone selection (`SIMULATED` on radar, no GPS or identity).
- Close with honest limits: all demo values are simulated unless authenticated hardware readings are sent; thresholds are configurable assumptions, not safety limits; SAJAK never controls gates or messages attendees.
