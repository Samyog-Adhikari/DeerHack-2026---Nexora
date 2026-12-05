const state = {
  running: false,
  elapsed: 0,
  speed: 10,
  scenario: "S2",
  arrivals: 20,
  staff: 3,
  queue: 8,
  attention: false,
  attentionLogged: false,
  lastTick: performance.now(),
  chartValues: [4, 4, 5, 5, 6, 6, 7, 8, 8],
  startedAt: null
};

const elements = {
  eventStatus: document.querySelector("#eventStatus"),
  streamStatus: document.querySelector("#streamStatus"),
  clock: document.querySelector("#clock"),
  totalOccupancy: document.querySelector("#totalOccupancy"),
  attentionCount: document.querySelector("#attentionCount"),
  attentionText: document.querySelector("#attentionText"),
  queueLength: document.querySelector("#queueLength"),
  queueGrowthTop: document.querySelector("#queueGrowthTop"),
  waitEstimate: document.querySelector("#waitEstimate"),
  radarQueue: document.querySelector("#radarQueue"),
  hallOccupancy: document.querySelector("#hallOccupancy"),
  hallDensity: document.querySelector("#hallDensity"),
  waitingOccupancy: document.querySelector("#waitingOccupancy"),
  arrivalRate: document.querySelector("#arrivalRate"),
  serviceRate: document.querySelector("#serviceRate"),
  queueGrowth: document.querySelector("#queueGrowth"),
  queueWait: document.querySelector("#queueWait"),
  clearTime: document.querySelector("#clearTime"),
  suggestedStaff: document.querySelector("#suggestedStaff"),
  staffCount: document.querySelector("#staffCount"),
  projectedService: document.querySelector("#projectedService"),
  projectedGrowth: document.querySelector("#projectedGrowth"),
  staffSlider: document.querySelector("#staffSlider"),
  scenarioSelect: document.querySelector("#scenarioSelect"),
  eventList: document.querySelector("#eventList"),
  zoneEntrance: document.querySelector("#zoneEntrance"),
  attentionRing: document.querySelector("#attentionRing"),
  attentionMarker: document.querySelector("#attentionMarker"),
  queueLine: document.querySelector("#queueLine"),
  queueArea: document.querySelector("#queueArea"),
  particles: document.querySelector("#particles"),
  toast: document.querySelector("#toast"),
  eventPill: document.querySelector(".event-pill"),
  liveIndicator: document.querySelector(".live-indicator")
};

const scenarioRates = {
  S1: { label: "Balanced venue", arrivals: 12, service: 12 },
  S2: { label: "Entry surge", arrivals: 20, service: 12 },
  S3: { label: "Slow exit", arrivals: 16, service: 10 },
  S5: { label: "Registration queue", arrivals: 20, service: 12 }
};

function serviceRate() {
  return Math.min(24, state.staff * 4);
}

function netGrowth() {
  return state.arrivals - serviceRate();
}

function formatClock(seconds) {
  const mins = Math.floor(seconds / 60).toString().padStart(2, "0");
  const secs = Math.floor(seconds % 60).toString().padStart(2, "0");
  return `${mins}:${secs}`;
}

function addEvent(message, kind = "neutral") {
  const row = document.createElement("li");
  const time = document.createElement("span");
  const symbol = document.createElement("span");
  const text = document.createElement("span");
  time.className = "event-time";
  time.textContent = formatClock(state.elapsed);
  symbol.className = `event-symbol ${kind}`;
  text.textContent = message;
  row.append(time, symbol, text);
  elements.eventList.prepend(row);
}

function showToast(message) {
  elements.toast.textContent = message;
  elements.toast.classList.add("show");
  window.clearTimeout(showToast.timeout);
  showToast.timeout = window.setTimeout(() => elements.toast.classList.remove("show"), 3200);
}

function updateChart() {
  const values = state.chartValues.slice(-9);
  const max = Math.max(20, ...values);
  const points = values.map((value, index) => {
    const x = index * 45;
    const y = 78 - (value / max) * 58;
    return `${x},${y.toFixed(1)}`;
  });
  const line = `M${points.join(" L")}`;
  elements.queueLine.setAttribute("d", line);
  elements.queueArea.setAttribute("d", `${line} L360,94 L0,94 Z`);
}

function updateAttention() {
  const growthSignal = state.running && state.elapsed >= 30 && netGrowth() > 0;
  const densitySignal = state.hallOccupancy / 120 >= 0.7;
  const queueSignal = state.queue > 12;
  const signals = [growthSignal, densitySignal, queueSignal].filter(Boolean).length;
  state.attention = signals >= 2;
  elements.attentionCount.textContent = state.attention ? "1" : "0";
  elements.attentionText.textContent = state.attention ? "Entrance · 2 indicators" : "Not flagged";
  elements.zoneEntrance.classList.toggle("zone-attention", state.attention);
  elements.attentionRing.setAttribute("opacity", state.attention ? "1" : "0");
  elements.attentionMarker.setAttribute("opacity", state.attention ? "1" : "0");
  if (state.attention && !state.attentionLogged) {
    state.attentionLogged = true;
    addEvent("Entrance joined the attention region: growth and density indicators are active.", "attention");
  }
  if (!state.attention) state.attentionLogged = false;
}

function render() {
  const service = serviceRate();
  const growth = netGrowth();
  const hallOccupancy = Math.round(92 + Math.max(0, state.elapsed / 15));
  const density = (hallOccupancy / 120).toFixed(2);
  const wait = service > 0 ? state.queue / service : 0;

  elements.totalOccupancy.textContent = String(184 + Math.round(state.elapsed / 30));
  elements.queueLength.textContent = String(Math.round(state.queue));
  elements.radarQueue.textContent = String(Math.round(state.queue));
  elements.hallOccupancy.textContent = String(hallOccupancy);
  elements.hallDensity.textContent = density;
  elements.waitingOccupancy.textContent = String(Math.max(0, Math.round(state.queue * 0.65)));
  elements.queueGrowthTop.textContent = `${growth > 0 ? "+" : ""}${growth} / min`;
  elements.arrivalRate.innerHTML = `${state.arrivals} <small>/ min</small>`;
  elements.serviceRate.innerHTML = `${service} <small>/ min</small>`;
  elements.queueGrowth.textContent = `${growth > 0 ? "+" : ""}${growth} / min`;
  elements.queueWait.textContent = `${wait.toFixed(1)} min`;
  elements.waitEstimate.innerHTML = `${wait.toFixed(1)}<small> min</small>`;
  elements.clearTime.textContent = growth < 0 ? `${(state.queue / Math.abs(growth)).toFixed(1)} min` : "Not clearing";
  elements.suggestedStaff.textContent = String(Math.ceil(state.arrivals / 4));
  elements.staffCount.textContent = String(state.staff);
  elements.projectedService.textContent = `${service} / min`;
  elements.projectedGrowth.textContent = `${growth > 0 ? "+" : ""}${growth} / min`;
  elements.clock.textContent = formatClock(state.elapsed);
  elements.streamStatus.textContent = state.running ? "LIVE · SIMULATED" : "PAUSED";
  elements.liveIndicator.classList.toggle("running", state.running);
  elements.eventPill.classList.toggle("running", state.running);
  elements.eventStatus.textContent = state.running ? "RUNNING" : "READY";

  updateAttention();
}

function resetScenario(logEvent = true) {
  state.running = false;
  state.elapsed = 0;
  state.queue = 8;
  state.staff = 3;
  state.attention = false;
  state.attentionLogged = false;
  state.chartValues = [4, 4, 5, 5, 6, 6, 7, 8, 8];
  elements.staffSlider.value = "3";
  document.querySelector("#startButton").disabled = false;
  document.querySelector("#pauseButton").disabled = true;
  if (logEvent) addEvent(`Scenario reset to ${scenarioRates[state.scenario].label}.`);
  render();
  updateChart();
}

function startScenario() {
  if (state.running) return;
  state.running = true;
  state.startedAt = performance.now();
  state.lastTick = performance.now();
  document.querySelector("#startButton").disabled = true;
  document.querySelector("#pauseButton").disabled = false;
  addEvent(`${scenarioRates[state.scenario].label} started. Inputs are simulated.`, "neutral");
  render();
}

function tick(now) {
  const delta = Math.min((now - state.lastTick) / 1000, 0.5);
  state.lastTick = now;
  if (state.running) {
    state.elapsed += delta * state.speed;
    state.queue = Math.max(0, 8 + netGrowth() * (state.elapsed / 60));
    if (Math.floor(state.elapsed / 5) !== Math.floor((state.elapsed - delta * state.speed) / 5)) {
      state.chartValues.push(Math.round(state.queue));
      state.chartValues = state.chartValues.slice(-9);
      updateChart();
    }
    render();
  }
  requestAnimationFrame(tick);
}

function drawParticles(now) {
  const zones = [
    { x: 80, y: 194, spreadX: 34, spreadY: 28 },
    { x: 235, y: 195, spreadX: 45, spreadY: 28 },
    { x: 455, y: 158, spreadX: 61, spreadY: 18 },
    { x: 455, y: 245, spreadX: 51, spreadY: 15 },
    { x: 649, y: 100, spreadX: 23, spreadY: 17 },
    { x: 649, y: 300, spreadX: 23, spreadY: 17 }
  ];
  const time = now / 1300;
  let markup = "";
  for (let index = 0; index < 38; index += 1) {
    const zone = zones[index % zones.length];
    const phase = time + index * 2.17;
    const x = zone.x + Math.sin(phase) * zone.spreadX * 0.72;
    const y = zone.y + Math.cos(phase * 1.31) * zone.spreadY * 0.72;
    markup += `<circle class="particle" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${index % 7 === 0 ? 2.8 : 2.1}"/>`;
  }
  elements.particles.innerHTML = markup;
  requestAnimationFrame(drawParticles);
}

document.querySelector("#startButton").addEventListener("click", startScenario);
document.querySelector("#pauseButton").addEventListener("click", () => {
  if (!state.running) return;
  state.running = false;
  document.querySelector("#startButton").disabled = false;
  document.querySelector("#pauseButton").disabled = true;
  addEvent("Scenario paused by operator.");
  render();
});
document.querySelector("#resetButton").addEventListener("click", () => resetScenario());
document.querySelector("#scenarioSelect").addEventListener("change", event => {
  state.scenario = event.target.value;
  state.arrivals = scenarioRates[state.scenario].arrivals;
  resetScenario(false);
  addEvent(`${scenarioRates[state.scenario].label} selected.`);
  render();
});
document.querySelectorAll("[data-speed]").forEach(button => {
  button.addEventListener("click", () => {
    state.speed = Number(button.dataset.speed);
    document.querySelectorAll("[data-speed]").forEach(item => item.setAttribute("aria-pressed", String(item === button)));
  });
});
elements.staffSlider.addEventListener("input", event => {
  state.staff = Number(event.target.value);
  render();
});
document.querySelector("#approveButton").addEventListener("click", () => {
  addEvent(`Plan approved for review: ${state.staff} staff. No action was sent.`, "approval");
  showToast("Logged locally for review. Nothing was sent to attendees.");
});
document.querySelector("#dismissNotice").addEventListener("click", () => {
  document.querySelector(".notice").remove();
});

document.querySelectorAll(".nav-link").forEach(link => {
  link.addEventListener("click", () => {
    document.querySelectorAll(".nav-link").forEach(item => item.classList.toggle("active", item === link));
  });
});

let displayedAge = 0;
window.setInterval(() => {
  displayedAge = (displayedAge + 0.1) % 1;
  document.querySelectorAll(".age").forEach(age => {
    age.textContent = displayedAge.toFixed(1);
  });
}, 1000);

render();
updateChart();
requestAnimationFrame(tick);
requestAnimationFrame(drawParticles);
