export interface ZoneState {
  zone_id: string;
  name: string;
  occupancy: number;
  density: number;
  reference_density: number;
  arrivals_30s: number;
  departures_30s: number;
  queue: number;
  wait_s: number | null;
  clear_s: number | null;
  indicators: string[];
  in_attention: boolean;
  in_unmeasured: boolean;
  provenance: string;
  age_s: number;
  quality: string;
}

export interface QueueInfo {
  conn_id: string;
  name: string;
  zone_id: string;
  arrival_per_min: number;
  service_per_min: number;
  capacity_per_min: number;
  growth_per_min: number;
  queue: number;
  wait_s: number | null;
  clear_s: number | null;
  staff: number;
  per_staff_rate_pm: number;
  needed_staff: number;
  rising: boolean;
  waiting_occupancy: number;
  provenance: string;
}

export interface ReplayInfo {
  active: boolean;
  replay_id: string;
  scenario: string;
  seed: number;
  label: string;
  mode_label: string;
  playing: boolean;
  index: number;
  total_frames: number;
  t: number;
}

export interface SimulatorInfo {
  event_id: string;
  venue_id: string;
  scenario: string;
  scenario_label: string;
  status: "running" | "paused" | string;
  speed: number;
  t: number;
  subscribers: number;
  provenance: string;
  mode: "SIMULATED" | "REPLAY" | string;
  replay: ReplayInfo | null;
}

export interface TickState {
  type?: string;
  t: number;
  venue_total: number;
  zones: ZoneState[];
  set_a: string[];
  set_u: string[];
  queue: QueueInfo[];
  doors?: Array<{ conn_id: string; flow_pm?: number }>;
  simulator: SimulatorInfo;
}

export interface Particle {
  id?: string | number;
  x: number;
  y: number;
  zone_id?: string;
}

export interface RouteLoad {
  name: string;
  baseline_load_pm: number;
  plan_load_pm: number;
  capacity_pm: number;
  plan_util: number;
}

export interface SuggestedStaffItem {
  needed: number;
  delta: number;
  evaluated_staff: number;
  projected_service_pm: number;
  projected_growth_pm: number;
  capacity_per_min: number;
  capped_by_capacity: boolean;
}

export interface PlanEvaluation {
  label?: string;
  suggested_staff: SuggestedStaffItem[];
  baseline_split: number[];
  plan_split: number[];
  route_loads: RouteLoad[];
  relieved: string[];
  newly_flagged: string[];
  baseline_attention: string[];
  plan_attention: string[];
}

export interface TimelineEvent {
  id: string;
  t: number;
  message: string;
  kind: "attention" | "approval" | "neutral";
}

export function formatClock(seconds: number): string {
  const safe = Math.max(0, Math.floor(Number(seconds) || 0));
  const mins = Math.floor(safe / 60)
    .toString()
    .padStart(2, "0");
  const secs = (safe % 60).toString().padStart(2, "0");
  return `${mins}:${secs}`;
}

export function formatSigned(value: number, decimals = 1): string {
  const num = Number(value) || 0;
  const fixed =
    Math.abs(num - Math.round(num)) < 0.05
      ? String(Math.round(num))
      : num.toFixed(decimals);
  if (num > 0) return `+${fixed}`;
  if (num < 0) return `-${fixed.replace(/^-/, "")}`;
  return "0";
}

export function formatDurationSeconds(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) {
    return "—";
  }
  if (seconds < 60) return `${Math.round(seconds)} s`;
  return `${(seconds / 60).toFixed(1)} min`;
}
