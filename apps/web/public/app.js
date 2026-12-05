const state = {
  tick: null,
  plan: null,
  staffOverride: 3,
  splitA: 60,
  chartValues: [],
  socket: null,
  lastPlanAt: 0,
  seenEvents: new Set(),
};

const elements = {
  eventStatus: document.querySelector("#eventStatus"),
  streamStatus: document.querySelector("#streamStatus"),
  clock: document.querySelector("#clock"),
  totalOccupancy: document.querySelector("#totalOccupancy"),
  dataAge: document.querySelector("#dataAge"),
  attentionCount: document.querySelector("#attentionCount"),
  attentionText: document.querySelector("#attentionText"),
  queueLength: document.querySelector("#queueLength"),
  queueGrowthTop: document.querySelector("#queueGrowthTop"),
  waitEstimate: document.querySelector("#waitEstimate"),
  outsideOccupancy: document.querySelector("#outsideOccupancy"),
  radarQueue: document.querySelector("#radarQueue"),
  regInRate: document.querySelector("#regInRate"),
  regOutRate: document.querySelector("#regOutRate"),
  hallOccupancy: document.querySelector("#hallOccupancy"),
  hallDensity: document.querySelector("#hallDensity"),
  waitingOccupancy: document.querySelector("#waitingOccupancy"),
  exitARate: document.querySelector("#exitARate"),
  exitBRate: document.querySelector("#exitBRate"),
  arrivalRate: document.querySelector("#arrivalRate"),
  serviceRate: document.querySelector("#serviceRate"),
  queueCurrent: document.querySelector("#queueCurrent"),
  queueGrowth: document.querySelector("#queueGrowth"),
  queueWait: document.querySelector("#queueWait"),
  clearTime: document.querySelector("#clearTime"),
  clearTimeRow: document.querySelector("#clearTimeRow"),
  suggestedStaff: document.querySelector("#suggestedStaff"),
  staffDelta: document.querySelector("#staffDelta"),
  staffCount: document.querySelector("#staffCount"),
  projectedService: document.querySelector("#projectedService"),
  projectedGrowth: document.querySelector("#projectedGrowth"),
  projectedCapacityCap: document.querySelector("#projectedCapacityCap"),
  staffSlider: document.querySelector("#staffSlider"),
  splitSlider: document.querySelector("#splitSlider"),
  splitDisplay: document.querySelector("#splitDisplay"),
  planReviewLabel: document.querySelector("#planReviewLabel"),
  baselineSplitText: document.querySelector("#baselineSplitText"),
  planSplitText: document.querySelector("#planSplitText"),
  routeLoadsContainer: document.querySelector("#routeLoadsContainer"),
  relievedZones: document.querySelector("#relievedZones"),
  newlyFlaggedZones: document.querySelector("#newlyFlaggedZones"),
  baselineAttention: document.querySelector("#baselineAttention"),
  planAttention: document.querySelector("#planAttention"),
  approvalResult: document.querySelector("#approvalResult"),
  scenarioSelect: document.querySelector("#scenarioSelect"),
  startButton: document.querySelector("#startButton"),
  pauseButton: document.querySelector("#pauseButton"),
  resetButton: document.querySelector("#resetButton"),
  replayBadge: document.querySelector("#replayBadge"),
  replayLoadBtn: document.querySelector("#replayLoadBtn"),
  replayPlayBtn: document.querySelector("#replayPlayBtn"),
  replayPauseBtn: document.querySelector("#replayPauseBtn"),
  replayResetBtn: document.querySelector("#replayResetBtn"),
  replayExitBtn: document.querySelector("#replayExitBtn"),
  approveButton: document.querySelector("#approveButton"),
  eventList: document.querySelector("#eventList"),
  zoneEntrance: document.querySelector("#zoneEntrance"),
  attentionRing: document.querySelector("#attentionRing"),
  attentionMarker: document.querySelector("#attentionMarker"),
  queueLine: document.querySelector("#queueLine"),
  queueArea: document.querySelector("#queueArea"),
  particles: document.querySelector("#particles"),
  toast: document.querySelector("#toast"),
  eventPill: document.querySelector(".event-pill"),
  liveIndicator: document.querySelector(".live-indicator"),
};

function formatClock(seconds) {
  const safe = Math.max(0, Math.floor(Number(seconds) || 0));
  const mins = Math.floor(safe / 60).toString().padStart(2, "0");
  const secs = (safe % 60).toString().padStart(2, "0");
  return `${mins}:${secs}`;
}

function formatSigned(value, decimals = 1) {
  const num = Number(value) || 0;
  const fixed = Math.abs(num - Math.round(num)) < 0.05 ? String(Math.round(num)) : num.toFixed(decimals);
  if (num > 0) return `+${fixed}`;
  if (num < 0) return `-${fixed.replace(/^-/, "")}`;
  return "0";
}

function formatDurationSeconds(seconds) {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) return "—";
  if (seconds < 60) return `${Math.round(seconds)} s`;
  return `${(seconds / 60).toFixed(1)} min`;
}

function showToast(message) {
  elements.toast.textContent = message;
  elements.toast.classList.add("show");
  window.clearTimeout(showToast.timeout);
  showToast.timeout = window.setTimeout(() => elements.toast.classList.remove("show"), 3500);
}

function addEvent(t, message, kind = "neutral", dedupeKey = null) {
  if (dedupeKey) {
    if (state.seenEvents.has(dedupeKey)) return;
    state.seenEvents.add(dedupeKey);
  }
  const row = document.createElement("li");
  const time = document.createElement("span");
  const symbol = document.createElement("span");
  const text = document.createElement("span");
  time.className = "event-time";
  time.textContent = formatClock(t);
  symbol.className = `event-symbol ${kind}`;
  text.textContent = message;
  row.append(time, symbol, text);
  elements.eventList.prepend(row);
  while (elements.eventList.children.length > 40) {
    elements.eventList.removeChild(elements.eventList.lastChild);
  }
}

function updateChart() {
  const values = state.chartValues.slice(-9);
  if (values.length === 0) return;
  const max = Math.max(10, ...values);
  const stepX = values.length > 1 ? 360 / (values.length - 1) : 360;
  const points = values.map((value, index) => {
    const x = index * stepX;
    const y = 78 - (value / max) * 58;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  const line = `M${points.join(" L")}`;
  elements.queueLine.setAttribute("d", line);
  elements.queueArea.setAttribute("d", `${line} L360,94 L0,94 Z`);
}

function renderParticles(particles) {
  if (!Array.isArray(particles)) return;
  const markup = particles
    .map((p) => {
      const cx = (Number(p.x) || 0) * 15;
      const cy = (Number(p.y) || 0) * 15;
      return `<circle class="particle" cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="2.3"/>`;
    })
    .join("");
  elements.particles.innerHTML = markup;
}

function renderTick(tick) {
  if (!tick) return;
  state.tick = tick;
  const sim = tick.simulator || {};
  const running = sim.status === "running";
  const isReplay = sim.mode === "REPLAY" && sim.replay;

  if (sim.scenario && elements.scenarioSelect.value !== sim.scenario) {
    elements.scenarioSelect.value = sim.scenario;
  }
  if (typeof sim.speed === "number") {
    document.querySelectorAll("[data-speed]").forEach((btn) => {
      btn.setAttribute("aria-pressed", String(Number(btn.dataset.speed) === sim.speed));
    });
  }

  elements.startButton.disabled = running || isReplay;
  elements.pauseButton.disabled = !running || isReplay;
  elements.clock.textContent = formatClock(tick.t);
  elements.streamStatus.textContent = isReplay
    ? `REPLAY / SIMULATED${running ? " · PLAYING" : " · PAUSED"}`
    : running
      ? "LIVE · SIMULATED"
      : "PAUSED";
  elements.replayBadge.hidden = !isReplay;
  elements.replayPlayBtn.disabled = !isReplay || Boolean(sim.replay?.playing);
  elements.replayPauseBtn.disabled = !isReplay || !Boolean(sim.replay?.playing);
  elements.replayResetBtn.disabled = !isReplay;
  elements.replayExitBtn.hidden = !isReplay;
  elements.liveIndicator.classList.toggle("running", running);
  elements.eventPill.classList.toggle("running", running);
  elements.eventStatus.textContent = isReplay ? "REPLAY" : running ? "RUNNING" : "PAUSED";

  elements.totalOccupancy.textContent = String(tick.venue_total ?? 0);
  const setA = tick.set_a || [];
  elements.attentionCount.textContent = String(setA.length);
  elements.attentionText.textContent = setA.length > 0 ? setA.join(", ") : "Not flagged";

  const zonesById = Object.fromEntries((tick.zones || []).map((z) => [z.zone_id, z]));
  const outside = zonesById.OUT;
  const hall = zonesById.HALL;
  const ent = zonesById.ENT;
  const exitA = zonesById.EXIT_A;
  const exitB = zonesById.EXIT_B;

  if (outside && elements.outsideOccupancy) {
    elements.outsideOccupancy.textContent = String(outside.occupancy ?? 0);
  }
  if (elements.dataAge) {
    const maxAge = Math.max(0, ...(tick.zones || []).map((z) => Number(z.age_s || 0)));
    elements.dataAge.textContent = maxAge.toFixed(1);
  }
  if (hall) {
    elements.hallOccupancy.textContent = String(hall.occupancy ?? 0);
    elements.hallDensity.textContent = Number(hall.density ?? 0).toFixed(2);
  }
  if (ent) {
    if (elements.regInRate) elements.regInRate.textContent = String(Math.round((Number(ent.arrivals_30s || 0) / 30) * 60));
    if (elements.regOutRate) elements.regOutRate.textContent = String(Math.round((Number(ent.departures_30s || 0) / 30) * 60));
  }
  if (exitA && elements.exitARate) {
    elements.exitARate.textContent = String(Math.round((Number(exitA.arrivals_30s || 0) / 30) * 60));
  }
  if (exitB && elements.exitBRate) {
    elements.exitBRate.textContent = String(Math.round((Number(exitB.arrivals_30s || 0) / 30) * 60));
  }

  const entAttention = setA.includes("ENT");
  elements.zoneEntrance.classList.toggle("zone-attention", entAttention);
  elements.attentionRing.setAttribute("opacity", entAttention ? "1" : "0");
  elements.attentionMarker.setAttribute("opacity", entAttention ? "1" : "0");

  const q = (tick.queue && tick.queue[0]) || null;
  if (q) {
    const queuePeople = Math.round(q.queue || 0);
    const arrivalPm = Number(q.arrival_per_min || 0);
    const servicePm = Number(q.service_per_min || 0);
    const growthPm = Number(q.growth_per_min || 0);

    elements.queueLength.textContent = String(queuePeople);
    elements.radarQueue.textContent = String(queuePeople);
    elements.waitingOccupancy.textContent = String(ent ? ent.occupancy : queuePeople);
    elements.queueGrowthTop.textContent = `${formatSigned(growthPm)} / min`;
    elements.waitEstimate.innerHTML = `${formatDurationSeconds(q.wait_s)}`;

    elements.arrivalRate.innerHTML = `${arrivalPm.toFixed(1)} <small>/ min</small>`;
    elements.serviceRate.innerHTML = `${servicePm.toFixed(1)} <small>/ min</small>`;
    elements.queueCurrent.textContent = `${queuePeople} people`;
    elements.queueGrowth.textContent = `${formatSigned(growthPm)} / min`;
    elements.queueWait.textContent = formatDurationSeconds(q.wait_s);

    // Show time to clear only when service > arrivals
    if (servicePm > arrivalPm && q.clear_s !== null && q.clear_s !== undefined) {
      elements.clearTimeRow.hidden = false;
      elements.clearTime.textContent = formatDurationSeconds(q.clear_s);
    } else {
      elements.clearTimeRow.hidden = true;
      elements.clearTime.textContent = "—";
    }

    state.chartValues.push(queuePeople);
    if (state.chartValues.length > 9) state.chartValues = state.chartValues.slice(-9);
    updateChart();
  }
}

function renderPlan(plan) {
  if (!plan) return;
  state.plan = plan;
  elements.planReviewLabel.textContent = plan.label || "scenario for review under stated assumptions";

  const staffItem = (plan.suggested_staff && plan.suggested_staff[0]) || null;
  if (staffItem) {
    elements.suggestedStaff.textContent = String(staffItem.needed);
    elements.staffDelta.textContent = `Suggested change: ${formatSigned(staffItem.delta, 0)}`;
    elements.staffCount.textContent = String(staffItem.evaluated_staff);
    elements.projectedService.textContent = `${staffItem.projected_service_pm.toFixed(1)} / min${staffItem.capped_by_capacity ? " (capped)" : ""}`;
    elements.projectedGrowth.textContent = `${formatSigned(staffItem.projected_growth_pm)} / min`;
    elements.projectedCapacityCap.innerHTML = `${staffItem.capacity_per_min.toFixed(0)} / min <span class="assumption-tag">ASSUMPTION</span>`;
  }

  const baseA = Math.round((plan.baseline_split?.[0] ?? 0.5) * 100);
  const baseB = Math.round((plan.baseline_split?.[1] ?? 0.5) * 100);
  const planA = Math.round((plan.plan_split?.[0] ?? 0.6) * 100);
  const planB = Math.round((plan.plan_split?.[1] ?? 0.4) * 100);
  elements.baselineSplitText.innerHTML = `Exit A ${baseA}% <i>·</i> Exit B ${baseB}%`;
  elements.planSplitText.innerHTML = `Exit A ${planA}% <i>·</i> Exit B ${planB}%`;

  const loads = plan.route_loads || [];
  elements.routeLoadsContainer.innerHTML = loads
    .map((route) => {
      const cap = route.capacity_pm > 0 ? route.capacity_pm : 1;
      const pct = Math.min(100, Math.round((route.plan_load_pm / cap) * 100));
      const over = route.plan_util > 1.0 ? " over" : "";
      return `
        <div>
          <span>${route.name} <span class="assumption-tag">ASSUMPTION</span></span>
          <strong>Base ${route.baseline_load_pm.toFixed(1)} · Plan ${route.plan_load_pm.toFixed(1)} / ${route.capacity_pm.toFixed(0)} pm</strong>
        </div>
        <div class="load-track"><span class="${over}" style="width: ${pct}%"></span></div>
      `;
    })
    .join("");

  const relieved = plan.relieved || [];
  const newlyFlagged = plan.newly_flagged || [];
  const baseAtt = plan.baseline_attention || [];
  const planAtt = plan.plan_attention || [];

  elements.relievedZones.textContent = relieved.length ? relieved.join(", ") : "None";
  elements.newlyFlaggedZones.textContent = newlyFlagged.length ? newlyFlagged.join(", ") : "None";
  elements.relievedZones.closest(".zone-diff-box")?.classList.toggle("relieved", relieved.length > 0);
  elements.newlyFlaggedZones.closest(".zone-diff-box")?.classList.toggle("flagged", newlyFlagged.length > 0);
  elements.baselineAttention.textContent = baseAtt.length ? baseAtt.join(", ") : "None";
  elements.planAttention.textContent = planAtt.length ? planAtt.join(", ") : "None";
}

async function evaluatePlan() {
  const splitA = state.splitA / 100;
  const splitB = (100 - state.splitA) / 100;
  try {
    const res = await fetch("/api/v1/plan/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        split: [splitA, splitB],
        registration_staff: state.staffOverride,
      }),
    });
    if (!res.ok) return;
    const data = await res.json();
    renderPlan(data);
  } catch (_err) {
    // Keep last evaluated plan if offline
  }
}

async function fetchInitialState() {
  try {
    const [stateRes, auditRes] = await Promise.all([
      fetch("/api/v1/state"),
      fetch("/api/v1/audit?limit=15"),
    ]);
    if (stateRes.ok) {
      const tick = await stateRes.json();
      renderTick(tick);
      await evaluatePlan();
    }
    if (auditRes.ok) {
      const audit = await auditRes.json();
      const entries = (audit.entries || []).slice().reverse();
      for (const entry of entries) {
        const kind =
          entry.action === "plan_approved_for_review"
            ? "approval"
            : entry.action === "flag_raised"
              ? "attention"
              : "neutral";
        const msg = entry.details?.message || `${entry.action}`;
        addEvent(entry.t, msg, kind, `audit-${entry.id}`);
      }
    }
  } catch (_err) {
    // Ignore transient startup errors
  }
}

function connectStream() {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${window.location.host}/api/v1/ws`);
  state.socket = ws;

  ws.addEventListener("message", (event) => {
    let payload;
    try {
      payload = JSON.parse(event.data);
    } catch {
      return;
    }
    if (payload.type === "state") {
      renderTick(payload);
      const now = Date.now();
      if (now - state.lastPlanAt > 2000) {
        state.lastPlanAt = now;
        evaluatePlan();
      }
    } else if (payload.type === "frame") {
      renderParticles(payload.particles);
    } else if (payload.type === "event" && payload.event) {
      const ev = payload.event;
      const kind =
        ev.kind === "plan_approved_for_review"
          ? "approval"
          : ev.kind === "flag_raised"
            ? "attention"
            : "neutral";
      addEvent(ev.t, ev.message, kind);
    }
  });

  ws.addEventListener("close", () => {
    window.setTimeout(connectStream, 2000);
  });
}

async function postControl(action, speed = null) {
  try {
    const res = await fetch("/api/v1/sim/control", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(speed === null ? { action } : { action, speed }),
    });
    if (!res.ok) showToast(`Simulation control failed (${res.status})`);
  } catch {
    showToast("Could not reach SAJAK API");
  }
}

elements.startButton.addEventListener("click", () => postControl("start"));
elements.pauseButton.addEventListener("click", () => postControl("pause"));
elements.resetButton.addEventListener("click", async () => {
  await postControl("reset");
  state.chartValues = [];
  await evaluatePlan();
});

async function controlReplay(action) {
  try {
    const res = await fetch("/api/v1/replay/control", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action }),
    });
    if (!res.ok) showToast(`Replay control failed (${res.status})`);
  } catch {
    showToast("Could not reach SAJAK API");
  }
}

elements.replayLoadBtn.addEventListener("click", async () => {
  try {
    const res = await fetch("/api/v1/replay/load", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ replay_id: "s2-entry-surge" }),
    });
    if (!res.ok) {
      showToast(`Could not load replay (${res.status})`);
      return;
    }
    state.chartValues = [];
    showToast("REPLAY / SIMULATED loaded: S2 Entry surge");
  } catch {
    showToast("Could not reach SAJAK API");
  }
});
elements.replayPlayBtn.addEventListener("click", () => controlReplay("play"));
elements.replayPauseBtn.addEventListener("click", () => controlReplay("pause"));
elements.replayResetBtn.addEventListener("click", () => {
  state.chartValues = [];
  controlReplay("reset");
});
elements.replayExitBtn.addEventListener("click", () => controlReplay("exit"));

elements.scenarioSelect.addEventListener("change", async (event) => {
  await fetch("/api/v1/sim/scenario", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ scenario: event.target.value }),
  });
  state.chartValues = [];
  await evaluatePlan();
});

document.querySelectorAll("[data-speed]").forEach((button) => {
  button.addEventListener("click", () => postControl("speed", Number(button.dataset.speed)));
});

elements.staffSlider.addEventListener("input", (event) => {
  state.staffOverride = Number(event.target.value);
  elements.staffCount.textContent = String(state.staffOverride);
  evaluatePlan();
});

elements.splitSlider.addEventListener("input", (event) => {
  state.splitA = Number(event.target.value);
  elements.splitDisplay.textContent = `${state.splitA}% / ${100 - state.splitA}%`;
  evaluatePlan();
});

elements.approveButton.addEventListener("click", async () => {
  const splitA = state.splitA / 100;
  const splitB = (100 - state.splitA) / 100;
  const message = `Plan approved for review (${state.splitA}/${100 - state.splitA} split, ${state.staffOverride} staff)`;
  const res = await fetch("/api/v1/plan/approve", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      split: [splitA, splitB],
      registration_staff: state.staffOverride,
    }),
  });
  if (!res.ok) return;
  const data = await res.json();
  elements.approvalResult.classList.add("logged");
  elements.approvalResult.textContent = `Logged for review; no action was sent. (audit #${data.audit_id} at ${formatClock(data.t)})`;
  showToast("Logged for review; no action was sent.");
});

document.querySelector("#dismissNotice")?.addEventListener("click", () => {
  document.querySelector(".notice")?.remove();
});

document.querySelectorAll(".nav-link").forEach((link) => {
  link.addEventListener("click", () => {
    document.querySelectorAll(".nav-link").forEach((item) => item.classList.toggle("active", item === link));
  });
});

fetchInitialState();
connectStream();
