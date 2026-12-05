"use client";

import * as React from "react";
import Link from "next/link";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Download,
  FileText,
  Info,
  Pause,
  Play,
  Radio,
  RotateCcw,
  Smartphone,
  Users,
  X,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Slider } from "@/components/ui/slider";
import { BlurFade } from "@/components/magicui/blur-fade";
import { BorderBeam } from "@/components/magicui/border-beam";
import { NumberTicker } from "@/components/magicui/number-ticker";
import { VenueRadar } from "@/components/radar/venue-radar";
import {
  formatClock,
  formatDurationSeconds,
  formatSigned,
  type Particle,
  type PlanEvaluation,
  type TickState,
  type TimelineEvent,
} from "@/lib/api/types";
import { cn } from "@/lib/utils";

export default function DashboardPage() {
  const [tick, setTick] = React.useState<TickState | null>(null);
  const [particles, setParticles] = React.useState<Particle[]>([]);
  const [plan, setPlan] = React.useState<PlanEvaluation | null>(null);
  const [staffOverride, setStaffOverride] = React.useState(3);
  const [splitA, setSplitA] = React.useState(60);
  const [chartValues, setChartValues] = React.useState<number[]>([]);
  const [events, setEvents] = React.useState<TimelineEvent[]>([
    { id: "init", t: 0, message: "Demo ready. Connecting to SAJAK stream…", kind: "neutral" },
  ]);
  const [noticeOpen, setNoticeOpen] = React.useState(true);
  const [approvalNote, setApprovalNote] = React.useState<{ text: string; logged: boolean }>({
    text: "Logged for review only. Nothing is sent to attendees or gates.",
    logged: false,
  });
  const [toast, setToast] = React.useState<string | null>(null);
  const [wsConnected, setWsConnected] = React.useState(false);

  const lastPlanAtRef = React.useRef(0);
  const seenEventsRef = React.useRef<Set<string>>(new Set());
  const toastTimerRef = React.useRef<number | null>(null);
  const staffRef = React.useRef(staffOverride);
  const splitRef = React.useRef(splitA);
  staffRef.current = staffOverride;
  splitRef.current = splitA;

  const showToast = React.useCallback((msg: string) => {
    setToast(msg);
    if (toastTimerRef.current) window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToast(null), 3500);
  }, []);

  const pushEvent = React.useCallback(
    (t: number, message: string, kind: TimelineEvent["kind"] = "neutral", dedupeKey?: string) => {
      if (dedupeKey) {
        if (seenEventsRef.current.has(dedupeKey)) return;
        seenEventsRef.current.add(dedupeKey);
      }
      const id = dedupeKey ?? `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setEvents((prev) => [{ id, t, message, kind }, ...prev].slice(0, 40));
    },
    []
  );

  const evaluatePlan = React.useCallback(
    async (customStaff?: number, customSplitA?: number) => {
      const s = customStaff ?? staffRef.current;
      const a = (customSplitA ?? splitRef.current) / 100;
      const b = 1 - a;
      try {
        const res = await fetch("/api/v1/plan/evaluate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ split: [a, b], registration_staff: s }),
        });
        if (!res.ok) return;
        const data: PlanEvaluation = await res.json();
        setPlan(data);
      } catch {
        // Keep last plan if offline
      }
    },
    []
  );

  const handleTick = React.useCallback((nextTick: TickState) => {
    setTick(nextTick);
    const q = nextTick.queue?.[0];
    if (q) {
      const qLen = Math.round(q.queue || 0);
      setChartValues((prev) => [...prev, qLen].slice(-12));
    }
  }, []);

  // Initial fetch
  React.useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [stateRes, auditRes] = await Promise.all([
          fetch("/api/v1/state"),
          fetch("/api/v1/audit?limit=15"),
        ]);
        if (!active) return;
        if (stateRes.ok) {
          const data: TickState = await stateRes.json();
          handleTick(data);
          await evaluatePlan();
        }
        if (auditRes.ok) {
          const audit = await auditRes.json();
          const entries = (audit.entries || []).slice().reverse();
          for (const entry of entries) {
            const kind: TimelineEvent["kind"] =
              entry.action === "plan_approved_for_review"
                ? "approval"
                : entry.action === "flag_raised"
                  ? "attention"
                  : "neutral";
            const msg = entry.details?.message || String(entry.action);
            pushEvent(entry.t, msg, kind, `audit-${entry.id}`);
          }
        }
      } catch {
        // Ignore transient startup errors
      }
    })();
    return () => {
      active = false;
    };
  }, [evaluatePlan, handleTick, pushEvent]);

  // WebSocket stream
  React.useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimer: number | null = null;
    let disposed = false;

    const connect = () => {
      if (disposed) return;
      const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
      ws = new WebSocket(`${proto}//${window.location.host}/api/v1/ws`);

      ws.addEventListener("open", () => setWsConnected(true));
      ws.addEventListener("message", (event) => {
        let payload: any;
        try {
          payload = JSON.parse(event.data);
        } catch {
          return;
        }
        if (payload.type === "state") {
          handleTick(payload as TickState);
          const now = Date.now();
          if (now - lastPlanAtRef.current > 2000) {
            lastPlanAtRef.current = now;
            evaluatePlan();
          }
        } else if (payload.type === "frame") {
          if (Array.isArray(payload.particles)) {
            setParticles(payload.particles);
          }
        } else if (payload.type === "event" && payload.event) {
          const ev = payload.event;
          const kind: TimelineEvent["kind"] =
            ev.kind === "plan_approved_for_review"
              ? "approval"
              : ev.kind === "flag_raised"
                ? "attention"
                : "neutral";
          pushEvent(ev.t, ev.message, kind);
        }
      });

      ws.addEventListener("close", () => {
        setWsConnected(false);
        if (!disposed) {
          reconnectTimer = window.setTimeout(connect, 2000);
        }
      });
    };

    connect();
    return () => {
      disposed = true;
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, [evaluatePlan, handleTick, pushEvent]);

  const sim = tick?.simulator ?? null;
  const running = sim?.status === "running";
  const isReplay = sim?.mode === "REPLAY" && Boolean(sim.replay);
  const q = tick?.queue?.[0] ?? null;
  const setA = tick?.set_a ?? [];
  const maxAge = Math.max(0, ...(tick?.zones ?? []).map((z) => Number(z.age_s || 0)));

  const postControl = async (action: string, speed?: number) => {
    try {
      if (action === "start" && isReplay) {
        await fetch("/api/v1/replay/control", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "exit" }),
        });
      }
      const res = await fetch("/api/v1/sim/control", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(speed === undefined ? { action } : { action, speed }),
      });
      if (!res.ok) showToast(`Simulation control failed (${res.status})`);
      if (action === "reset") {
        setChartValues([]);
        await evaluatePlan();
      }
    } catch {
      showToast("Could not reach SAJAK API");
    }
  };

  const changeScenario = async (scenario: string) => {
    try {
      if (isReplay) {
        await fetch("/api/v1/replay/control", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "exit" }),
        });
      }
      const res = await fetch("/api/v1/sim/scenario", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scenario }),
      });
      if (!res.ok) {
        showToast(`Scenario switch failed (${res.status})`);
        return;
      }
      setChartValues([]);
      await evaluatePlan();
    } catch {
      showToast("Could not reach SAJAK API");
    }
  };

  const controlReplay = async (action: string) => {
    try {
      const res = await fetch("/api/v1/replay/control", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action }),
      });
      if (!res.ok) showToast(`Replay control failed (${res.status})`);
      if (action === "reset") setChartValues([]);
    } catch {
      showToast("Could not reach SAJAK API");
    }
  };

  const loadReplay = async () => {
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
      setChartValues([]);
      showToast("REPLAY / SIMULATED loaded: S2 Entry surge");
    } catch {
      showToast("Could not reach SAJAK API");
    }
  };

  const approvePlan = async () => {
    const a = splitA / 100;
    const b = (100 - splitA) / 100;
    const message = `Plan approved for review (${splitA}/${100 - splitA} split, ${staffOverride} staff)`;
    try {
      const res = await fetch("/api/v1/plan/approve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, split: [a, b], registration_staff: staffOverride }),
      });
      if (!res.ok) {
        showToast(`Approval failed (${res.status})`);
        return;
      }
      const data = await res.json();
      setApprovalNote({
        text: `Logged for review; no action was sent. (audit #${data.audit_id} at ${formatClock(data.t)})`,
        logged: true,
      });
      showToast("Logged for review; no action was sent.");
    } catch {
      showToast("Could not reach SAJAK API");
    }
  };

  // Queue SVG chart path
  const chartPath = React.useMemo(() => {
    const vals = chartValues.length > 0 ? chartValues : [0, 0];
    const max = Math.max(10, ...vals);
    const stepX = vals.length > 1 ? 360 / (vals.length - 1) : 360;
    const pts = vals.map((v, i) => {
      const x = i * stepX;
      const y = 78 - (v / max) * 58;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    });
    const line = `M${pts.join(" L")}`;
    return { line, area: `${line} L360,94 L0,94 Z` };
  }, [chartValues]);

  const queuePeople = Math.round(q?.queue ?? 0);
  const arrivalPm = Number(q?.arrival_per_min ?? 0);
  const servicePm = Number(q?.service_per_min ?? 0);
  const growthPm = Number(q?.growth_per_min ?? 0);
  const staffItem = plan?.suggested_staff?.[0] ?? null;

  return (
    <div className="min-h-screen bg-background text-foreground lg:flex">
      {/* Sidebar */}
      <aside className="flex flex-col justify-between border-b border-border bg-[#0b1017] p-4 lg:sticky lg:top-0 lg:h-screen lg:w-60 lg:shrink-0 lg:border-b-0 lg:border-r">
        <div>
          <a href="#overview" className="flex items-center gap-3 px-1 pb-5">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-sky-500/20 text-lg font-extrabold text-sky-300 ring-1 ring-sky-400/30">
              S
            </span>
            <div>
              <div className="text-sm font-bold tracking-[0.14em]">SAJAK</div>
              <div className="text-[9px] tracking-[0.14em] text-muted-foreground">
                VENUE INTELLIGENCE
              </div>
            </div>
          </a>

          <div className="rounded-lg border border-border bg-card/80 p-3">
            <div className="text-[9px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Active Venue
            </div>
            <div className="mt-1 text-xs font-semibold">DeerHack Hall</div>
            <div className="mt-1 flex items-center gap-1.5 text-[11px] text-muted-foreground">
              <span
                className={cn(
                  "h-1.5 w-1.5 rounded-full",
                  wsConnected ? "bg-emerald-400" : "bg-amber-400"
                )}
              />
              {wsConnected ? "Stream connected" : "Reconnecting…"}
            </div>
          </div>

          <nav className="mt-5 grid grid-cols-2 gap-1 sm:flex sm:flex-wrap lg:grid lg:grid-cols-1" aria-label="Main navigation">
            <a
              href="#overview"
              className="flex items-center gap-2.5 rounded-md bg-accent px-3 py-2 text-xs font-medium text-foreground shadow-[inset_2px_0_0_#38bdf8]"
            >
              <Activity className="h-3.5 w-3.5 text-sky-400" /> Overview
            </a>
            <a
              href="#queue"
              className="flex items-center gap-2.5 rounded-md px-3 py-2 text-xs font-medium text-muted-foreground hover:bg-accent/60 hover:text-foreground"
            >
              <Users className="h-3.5 w-3.5" /> Queue intelligence
            </a>
            <a
              href="#planner"
              className="flex items-center gap-2.5 rounded-md px-3 py-2 text-xs font-medium text-muted-foreground hover:bg-accent/60 hover:text-foreground"
            >
              <CheckCircle2 className="h-3.5 w-3.5" /> Staff planner
            </a>
            <a
              href="#timeline"
              className="flex items-center gap-2.5 rounded-md px-3 py-2 text-xs font-medium text-muted-foreground hover:bg-accent/60 hover:text-foreground"
            >
              <Clock className="h-3.5 w-3.5" /> Event timeline
            </a>
          </nav>
        </div>

        <div className="mt-5 hidden space-y-3 lg:block">
          <div className="rounded-lg border border-border bg-card/70 p-3">
            <div className="text-[9px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Data Mode
            </div>
            <div className="mt-1.5 flex items-center gap-1.5 text-[11px] font-semibold">
              <span className="h-2 w-2 rounded-full bg-sky-400" />
              {isReplay ? "REPLAY / SIMULATED" : "SIMULATED"}
            </div>
            <p className="mt-1.5 text-[10px] leading-relaxed text-muted-foreground">
              This demo uses synthetic values. It does not measure a real crowd.
            </p>
          </div>
          <div className="flex items-center gap-2.5 px-1">
            <span className="grid h-7 w-7 place-items-center rounded-full bg-secondary text-xs font-bold text-sky-200">
              O
            </span>
            <div className="text-[11px]">
              <div className="font-semibold">Demo Operator</div>
              <div className="text-[10px] text-muted-foreground">Local session</div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main id="overview" className="min-w-0 flex-1 px-4 py-5 sm:px-6 lg:px-8">
        {/* Topbar */}
        <header className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-[11px] text-muted-foreground">
              Venues <span className="px-1 text-slate-600">/</span> DeerHack Hall
            </div>
            <h1 className="mt-0.5 text-xl font-semibold tracking-tight sm:text-2xl">
              Live venue overview
            </h1>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <a
              className={buttonVariants({ variant: "outline", size: "sm" })}
              href="/api/v1/analytics/latest/report.html"
              target="_blank"
              rel="noopener"
            >
              <FileText className="h-3.5 w-3.5" />
              Printable report
            </a>
            <a
              className={buttonVariants({ variant: "outline", size: "sm" })}
              href="/api/v1/analytics/latest/readings.csv"
              download
            >
              <Download className="h-3.5 w-3.5" />
              Export CSV
            </a>
            <Link className={buttonVariants({ variant: "outline", size: "sm" })} href="/join">
              <Smartphone className="h-3.5 w-3.5" />
              Phone join
            </Link>
            <Badge variant={running ? "emerald" : "secondary"} className="px-2.5 py-1">
              <Radio className={cn("h-3 w-3", running && "animate-pulse text-emerald-400")} />
              {isReplay ? "REPLAY" : running ? "RUNNING" : "PAUSED"}
            </Badge>
            <span className="min-w-[44px] text-right text-xs font-medium tabular-nums text-muted-foreground">
              {formatClock(tick?.t ?? 0)}
            </span>
          </div>
        </header>

        {/* Notice */}
        {noticeOpen && (
          <div className="mb-4 flex items-center gap-3 rounded-lg border border-border bg-card/80 px-3.5 py-2.5 text-xs text-muted-foreground">
            <Info className="h-4 w-4 shrink-0 text-sky-400" />
            <p className="leading-relaxed">
              <strong className="text-foreground">Demo data:</strong> values are SIMULATED.
              Capacity, density and attention thresholds are ASSUMPTIONS—not safety limits.
              Operators make all decisions.
            </p>
            <button
              type="button"
              onClick={() => setNoticeOpen(false)}
              aria-label="Dismiss notice"
              className="ml-auto rounded p-1 text-muted-foreground hover:bg-accent hover:text-foreground"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Metric Cards */}
        <section className="mb-4 grid grid-cols-2 gap-3 xl:grid-cols-4" aria-label="Venue summary">
          <BlurFade delay={0.02}>
            <Card className="p-4">
              <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                <span>Total occupancy</span>
                <span className="grid h-6 w-6 place-items-center rounded-md bg-sky-500/15 text-sky-400">
                  <Users className="h-3.5 w-3.5" />
                </span>
              </div>
              <div className="mt-2 text-2xl font-semibold tracking-tight">
                <NumberTicker value={tick?.venue_total ?? 0} />
              </div>
              <div className="mt-2 flex items-center justify-between text-[10px] text-muted-foreground">
                <Badge variant="default">SIMULATED</Badge>
                <span className="tabular-nums">updated {maxAge.toFixed(1)}s ago</span>
              </div>
            </Card>
          </BlurFade>

          <BlurFade delay={0.05}>
            <Card className="p-4">
              {setA.length > 0 && (
                <BorderBeam size={140} duration={5} colorFrom="#f59e0b" colorTo="#ef4444" />
              )}
              <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                <span>Attention regions</span>
                <span className="grid h-6 w-6 place-items-center rounded-md bg-amber-500/15 text-amber-400">
                  <AlertTriangle className="h-3.5 w-3.5" />
                </span>
              </div>
              <div className="mt-2 text-2xl font-semibold tracking-tight">
                <NumberTicker value={setA.length} />
              </div>
              <div className="mt-2 flex items-center justify-between gap-2 text-[10px] text-muted-foreground">
                <span className="truncate">{setA.length > 0 ? setA.join(", ") : "Not flagged"}</span>
                <Badge variant={setA.length > 0 ? "amber" : "default"}>SIMULATED</Badge>
              </div>
            </Card>
          </BlurFade>

          <BlurFade delay={0.08}>
            <Card className="p-4">
              <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                <span>Registration queue</span>
                <span className="grid h-6 w-6 place-items-center rounded-md bg-violet-500/15 text-violet-400">
                  <Activity className="h-3.5 w-3.5" />
                </span>
              </div>
              <div className="mt-2 text-2xl font-semibold tracking-tight">
                <NumberTicker value={queuePeople} />{" "}
                <span className="text-xs font-normal text-muted-foreground">people</span>
              </div>
              <div className="mt-2 flex items-center justify-between text-[10px] text-muted-foreground">
                <span className="tabular-nums">{formatSigned(growthPm)} / min</span>
                <Badge variant="default">SIMULATED</Badge>
              </div>
            </Card>
          </BlurFade>

          <BlurFade delay={0.11}>
            <Card className="p-4">
              <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                <span>Service estimate</span>
                <span className="grid h-6 w-6 place-items-center rounded-md bg-emerald-500/15 text-emerald-400">
                  <Clock className="h-3.5 w-3.5" />
                </span>
              </div>
              <div className="mt-2 text-2xl font-semibold tracking-tight tabular-nums">
                {formatDurationSeconds(q?.wait_s)}
              </div>
              <div className="mt-2 flex items-center justify-between text-[10px] text-muted-foreground">
                <span>Queue ÷ service rate</span>
                <Badge variant="emerald">ESTIMATED</Badge>
              </div>
            </Card>
          </BlurFade>
        </section>

        {/* Main Content Grid */}
        <section className="grid grid-cols-1 items-start gap-4 xl:grid-cols-[minmax(0,1.6fr)_minmax(320px,1fr)]">
          {/* Left Column */}
          <div className="grid min-w-0 gap-4">
            <VenueRadar
              zones={tick?.zones ?? []}
              setA={setA}
              queue={q}
              particles={particles}
              sim={sim}
            />

            {/* Controls Panel */}
            <Card className="p-4">
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div className="min-w-[190px] flex-1">
                  <label
                    htmlFor="scenarioSelect"
                    className="block text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground"
                  >
                    Scenario
                  </label>
                  <select
                    id="scenarioSelect"
                    value={sim?.scenario ?? "S1"}
                    onChange={(e) => changeScenario(e.target.value)}
                    className="mt-1.5 h-8 w-full rounded-md border border-input bg-background px-2.5 text-xs text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    <option value="S1">S1 · Balanced venue</option>
                    <option value="S2">S2 · Entry surge</option>
                    <option value="S3">S3 · Slow exit</option>
                    <option value="S5">S5 · Registration queue (20 vs 12)</option>
                  </select>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Button
                    type="button"
                    variant="default"
                    disabled={running && !isReplay}
                    onClick={() => postControl("start")}
                  >
                    <Play className="h-3.5 w-3.5" />
                    Start scenario
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    disabled={!running || isReplay}
                    onClick={() => postControl("pause")}
                  >
                    <Pause className="h-3.5 w-3.5" />
                    Pause
                  </Button>
                  <Button type="button" variant="outline" onClick={() => postControl("reset")}>
                    <RotateCcw className="h-3.5 w-3.5" />
                    Reset
                  </Button>
                </div>

                <div>
                  <div className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    Speed
                  </div>
                  <div className="mt-1.5 inline-flex rounded-md border border-border bg-background p-0.5">
                    {[1, 5, 10].map((spd) => (
                      <button
                        key={spd}
                        type="button"
                        onClick={() => postControl("speed", spd)}
                        aria-pressed={sim?.speed === spd}
                        className={cn(
                          "rounded px-2.5 py-1 text-[11px] font-medium transition-colors cursor-pointer",
                          sim?.speed === spd
                            ? "bg-secondary text-sky-300"
                            : "text-muted-foreground hover:text-foreground"
                        )}
                      >
                        {spd}×
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* Offline Replay Strip */}
              <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2 border-t border-border/70 pt-3">
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    Offline Replay
                  </span>
                  {isReplay && <Badge variant="amber">REPLAY / SIMULATED</Badge>}
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <Button type="button" variant="secondary" size="sm" onClick={loadReplay}>
                    Load S2 replay
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={!isReplay || Boolean(sim?.replay?.playing)}
                    onClick={() => controlReplay("play")}
                  >
                    Play
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={!isReplay || !Boolean(sim?.replay?.playing)}
                    onClick={() => controlReplay("pause")}
                  >
                    Pause
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={!isReplay}
                    onClick={() => controlReplay("reset")}
                  >
                    Reset
                  </Button>
                  {isReplay && (
                    <Button
                      type="button"
                      variant="emerald"
                      size="sm"
                      onClick={() => controlReplay("exit")}
                    >
                      Exit to Live
                    </Button>
                  )}
                </div>
              </div>
            </Card>

            {/* Event Timeline */}
            <Card id="timeline">
              <CardHeader className="border-b border-border/60 pb-3">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    Auditable Activity
                  </p>
                  <CardTitle className="mt-0.5">Event timeline</CardTitle>
                </div>
                <Badge variant="secondary">LOCAL DEMO LOG</Badge>
              </CardHeader>
              <CardContent className="p-0">
                <ol className="max-h-52 divide-y divide-border/60 overflow-auto px-4">
                  {events.map((ev) => (
                    <li
                      key={ev.id}
                      className="grid grid-cols-[44px_10px_1fr] items-start gap-2.5 py-2.5 text-xs"
                    >
                      <span className="tabular-nums text-muted-foreground">
                        {formatClock(ev.t)}
                      </span>
                      <span
                        className={cn(
                          "mt-1.5 h-2 w-2 rounded-full",
                          ev.kind === "attention"
                            ? "bg-amber-400"
                            : ev.kind === "approval"
                              ? "bg-emerald-400"
                              : "bg-sky-400"
                        )}
                      />
                      <span className="text-slate-200">{ev.message}</span>
                    </li>
                  ))}
                </ol>
              </CardContent>
            </Card>
          </div>

          {/* Right Column */}
          <div className="grid min-w-0 gap-4 md:grid-cols-2 xl:grid-cols-1">
            {/* Queue Intelligence */}
            <Card id="queue">
              <CardHeader className="border-b border-border/60 pb-3">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    Service Point
                  </p>
                  <CardTitle className="mt-0.5">Queue intelligence</CardTitle>
                </div>
                <Badge variant="default">SIMULATED</Badge>
              </CardHeader>
              <CardContent className="space-y-3 pt-3">
                <div className="flex items-center gap-3">
                  <span className="grid h-8 w-8 place-items-center rounded-lg border border-border bg-secondary text-xs font-bold text-sky-200">
                    R
                  </span>
                  <div>
                    <div className="text-xs font-semibold">Registration desk</div>
                    <div className="text-[11px] text-muted-foreground">
                      Waiting area: Main Hall
                    </div>
                  </div>
                </div>

                <div className="divide-y divide-border/60 border-t border-border/60 text-xs">
                  <div className="flex justify-between py-2">
                    <span className="text-muted-foreground">Arrivals</span>
                    <strong className="tabular-nums">{arrivalPm.toFixed(1)} / min</strong>
                  </div>
                  <div className="flex justify-between py-2">
                    <span className="text-muted-foreground">Service rate</span>
                    <strong className="tabular-nums">{servicePm.toFixed(1)} / min</strong>
                  </div>
                </div>

                <div className="border-t border-border/60 pt-2.5">
                  <div className="mb-1.5 flex items-center justify-between text-[11px]">
                    <span className="text-muted-foreground">Queue trend</span>
                    <span className="text-[9px] uppercase tracking-wider text-muted-foreground">
                      Last 60 sec · simulated
                    </span>
                  </div>
                  <svg viewBox="0 0 360 94" className="h-20 w-full overflow-visible">
                    <path
                      d="M0 20 H360 M0 48 H360 M0 76 H360"
                      fill="none"
                      stroke="#1f2d3b"
                      strokeDasharray="3 5"
                    />
                    <path d={chartPath.area} fill="rgba(56, 189, 248, 0.14)" />
                    <path
                      d={chartPath.line}
                      fill="none"
                      stroke="#38bdf8"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                </div>

                <div className="grid grid-cols-2 gap-3 border-t border-border/60 pt-3 text-xs">
                  <div>
                    <div className="text-[10px] text-muted-foreground">Current queue</div>
                    <div className="mt-0.5 font-semibold tabular-nums">{queuePeople} people</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground">Net growth / min</div>
                    <div className="mt-0.5 font-semibold tabular-nums">
                      {formatSigned(growthPm)} / min
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground">Estimated wait</div>
                    <div className="mt-0.5 font-semibold tabular-nums">
                      {formatDurationSeconds(q?.wait_s)}
                    </div>
                  </div>
                  {servicePm > arrivalPm && q?.clear_s != null && (
                    <div>
                      <div className="text-[10px] text-muted-foreground">Time to clear</div>
                      <div className="mt-0.5 font-semibold tabular-nums">
                        {formatDurationSeconds(q.clear_s)}
                      </div>
                    </div>
                  )}
                </div>

                <p className="text-[10px] leading-relaxed text-muted-foreground">
                  <Badge variant="amber" className="mr-1.5">
                    ASSUMPTION
                  </Badge>
                  Service rates and queue thresholds are scenario assumptions, not measured venue
                  performance.
                </p>
              </CardContent>
            </Card>

            {/* Staff Planner */}
            <Card id="planner">
              <CardHeader className="border-b border-border/60 pb-3">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    Human Review
                  </p>
                  <CardTitle className="mt-0.5">Staff planner</CardTitle>
                </div>
                <Badge variant="emerald">ESTIMATED</Badge>
              </CardHeader>
              <CardContent className="space-y-3 pt-3">
                <div className="flex items-end justify-between rounded-lg border border-border bg-background/60 p-3">
                  <div>
                    <div className="text-[9px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                      Suggested Staff
                    </div>
                    <div className="mt-0.5 text-2xl font-bold tabular-nums">
                      {staffItem?.needed ?? 5}
                    </div>
                    <div className="text-[11px] text-muted-foreground tabular-nums">
                      Suggested change: {formatSigned(staffItem?.delta ?? 2, 0)}
                    </div>
                  </div>
                  <span className="text-[10px] text-muted-foreground">
                    Suggestion for human review
                  </span>
                </div>

                <div>
                  <div className="mb-2 flex justify-between text-xs">
                    <span className="text-muted-foreground">Staff count (override)</span>
                    <strong className="tabular-nums">{staffOverride} people</strong>
                  </div>
                  <Slider
                    min={0}
                    max={10}
                    value={staffOverride}
                    onChange={(e) => {
                      const val = Number(e.target.value);
                      setStaffOverride(val);
                      evaluatePlan(val, undefined);
                    }}
                  />
                  <div className="mt-1 flex justify-between text-[10px] text-muted-foreground">
                    <span>0</span>
                    <span>10</span>
                  </div>
                </div>

                <div className="grid grid-cols-[1fr_auto] gap-y-2 border-t border-border/60 pt-3 text-xs">
                  <span className="text-muted-foreground">Projected service</span>
                  <strong className="tabular-nums">
                    {staffItem
                      ? `${staffItem.projected_service_pm.toFixed(1)} / min${staffItem.capped_by_capacity ? " (capped)" : ""}`
                      : "12.0 / min"}
                  </strong>
                  <span className="text-muted-foreground">Projected queue growth</span>
                  <strong className="tabular-nums">
                    {staffItem ? `${formatSigned(staffItem.projected_growth_pm)} / min` : "+8 / min"}
                  </strong>
                  <span className="text-muted-foreground">Assumed capacity cap</span>
                  <strong className="flex items-center gap-1.5 tabular-nums">
                    {staffItem ? `${staffItem.capacity_per_min.toFixed(0)} / min` : "48 / min"}
                    <Badge variant="amber">ASSUMPTION</Badge>
                  </strong>
                </div>

                <Button type="button" variant="secondary" className="w-full" onClick={approvePlan}>
                  Approve for review
                </Button>
                <p
                  className={cn(
                    "text-center text-[10px] leading-relaxed",
                    approvalNote.logged ? "text-emerald-400" : "text-muted-foreground"
                  )}
                >
                  {approvalNote.text}
                </p>
              </CardContent>
            </Card>

            {/* Scenario Comparison */}
            <Card id="compare" className="md:col-span-2 xl:col-span-1">
              <CardHeader className="border-b border-border/60 pb-3">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    Scenario Comparison
                  </p>
                  <CardTitle className="mt-0.5">Baseline vs. plan</CardTitle>
                </div>
                <Badge variant="default">SIMULATED</Badge>
              </CardHeader>
              <CardContent className="space-y-3 pt-3">
                <div className="rounded-md border border-border bg-background/60 px-2.5 py-1.5 text-[10px] uppercase tracking-wider text-muted-foreground">
                  {plan?.label || "scenario for review under stated assumptions"}
                </div>

                <div>
                  <div className="mb-2 flex justify-between text-xs">
                    <span className="text-muted-foreground">Exit A / Exit B split</span>
                    <strong className="tabular-nums">
                      {splitA}% / {100 - splitA}%
                    </strong>
                  </div>
                  <Slider
                    min={10}
                    max={90}
                    step={5}
                    value={splitA}
                    onChange={(e) => {
                      const val = Number(e.target.value);
                      setSplitA(val);
                      evaluatePlan(undefined, val);
                    }}
                  />
                  <div className="mt-1 flex justify-between text-[10px] text-muted-foreground">
                    <span>10 / 90</span>
                    <span>50 / 50</span>
                    <span>90 / 10</span>
                  </div>
                </div>

                <div className="divide-y divide-border/60 text-xs">
                  <div className="flex justify-between py-2">
                    <span className="text-muted-foreground">Baseline split</span>
                    <strong className="tabular-nums">
                      Exit A {Math.round((plan?.baseline_split?.[0] ?? 0.5) * 100)}% · Exit B{" "}
                      {Math.round((plan?.baseline_split?.[1] ?? 0.5) * 100)}%
                    </strong>
                  </div>
                  <div className="flex justify-between py-2">
                    <span className="text-muted-foreground">Plan split</span>
                    <strong className="tabular-nums">
                      Exit A {Math.round((plan?.plan_split?.[0] ?? splitA / 100) * 100)}% · Exit B{" "}
                      {Math.round((plan?.plan_split?.[1] ?? (100 - splitA) / 100) * 100)}%
                    </strong>
                  </div>
                </div>

                {/* Route loads */}
                <div className="space-y-2.5">
                  {(plan?.route_loads ?? []).map((route) => {
                    const cap = route.capacity_pm > 0 ? route.capacity_pm : 1;
                    const pct = Math.min(100, Math.round((route.plan_load_pm / cap) * 100));
                    const over = route.plan_util > 1.0;
                    return (
                      <div key={route.name} className="space-y-1">
                        <div className="flex items-center justify-between gap-2 text-[11px]">
                          <span className="text-muted-foreground">{route.name}</span>
                          <strong className="tabular-nums">
                            Base {route.baseline_load_pm.toFixed(1)} · Plan{" "}
                            {route.plan_load_pm.toFixed(1)} / {route.capacity_pm.toFixed(0)} pm
                          </strong>
                        </div>
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-secondary">
                          <div
                            className={cn(
                              "h-full rounded-full transition-all",
                              over ? "bg-amber-400" : "bg-sky-400"
                            )}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div className="rounded-lg border border-border bg-background/60 p-2.5">
                    <div className="text-[9px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                      Relieved Zones
                    </div>
                    <div
                      className={cn(
                        "mt-1 text-xs font-semibold",
                        (plan?.relieved?.length ?? 0) > 0 && "text-emerald-400"
                      )}
                    >
                      {plan?.relieved?.length ? plan.relieved.join(", ") : "None"}
                    </div>
                  </div>
                  <div className="rounded-lg border border-border bg-background/60 p-2.5">
                    <div className="text-[9px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                      Newly Flagged
                    </div>
                    <div
                      className={cn(
                        "mt-1 text-xs font-semibold",
                        (plan?.newly_flagged?.length ?? 0) > 0 && "text-amber-400"
                      )}
                    >
                      {plan?.newly_flagged?.length ? plan.newly_flagged.join(", ") : "None"}
                    </div>
                  </div>
                </div>

                <div className="divide-y divide-border/60 text-xs">
                  <div className="flex justify-between py-2">
                    <span className="text-muted-foreground">Baseline attention</span>
                    <strong>
                      {plan?.baseline_attention?.length ? plan.baseline_attention.join(", ") : "None"}
                    </strong>
                  </div>
                  <div className="flex justify-between py-2">
                    <span className="text-muted-foreground">Plan attention</span>
                    <strong>
                      {plan?.plan_attention?.length ? plan.plan_attention.join(", ") : "None"}
                    </strong>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </section>

        <footer className="mt-6 flex flex-wrap items-center justify-between gap-2 border-t border-border/60 pt-4 text-[11px] text-muted-foreground">
          <span>SAJAK explains; trained humans decide.</span>
          <span>All displayed crowd values in this demo are simulated or estimated.</span>
        </footer>
      </main>

      {toast && (
        <div
          role="status"
          aria-live="polite"
          className="fixed bottom-5 right-5 z-50 rounded-lg border border-emerald-500/40 bg-[#10241d] px-4 py-2.5 text-xs font-medium text-emerald-200 shadow-xl"
        >
          {toast}
        </div>
      )}
    </div>
  );
}
