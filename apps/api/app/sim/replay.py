"""Deterministic fixed-seed session runner and offline replay loader."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.config import DEFAULT_THRESHOLDS, REPO_ROOT, Thresholds
from app.engine import tick as tick_engine
from app.engine.state import VenueState
from app.schemas.venue import Venue
from app.schemas.zone_state import TickOut
from app.sim.scenarios import SCENARIOS

REPLAY_DIR = REPO_ROOT / "replay"


def run_fixed_seed_session(
    venue: Venue,
    scenario_id: str = "S2",
    *,
    duration_s: float = 60.0,
    seed: int = 42,
    thresholds: Thresholds = DEFAULT_THRESHOLDS,
) -> dict:
    """Run a deterministic fixed-seed simulation and return a serializable replay payload."""
    if scenario_id not in SCENARIOS:
        raise KeyError(scenario_id)
    scenario = SCENARIOS[scenario_id]
    state = VenueState.from_venue(venue, thresholds)
    for conn_id, capacity in scenario.capacity:
        state.set_capacity(conn_id, capacity, now=0.0)
    state.drain_events()
    state.start_scenario(scenario.id, now=0.0)

    dt = 0.1
    entry_pool = 0.0
    move_pool: dict[str, float] = {conn.conn_id: 0.0 for conn in venue.connections}
    frames: list[dict] = []
    t = 0.0
    last_publish = 0.0

    steps = int(round(duration_s / dt))
    for _ in range(steps):
        t = round(t + dt, 3)
        entry_pool += scenario.entry_per_min(t) / 60.0 * dt
        entered_now = int(entry_pool)
        if entered_now:
            entry_pool -= entered_now
            state.record_crossing("door1", entered_now, now=t, provenance="SIMULATED")

        for conn in venue.connections:
            if venue.zone(conn.from_zone).kind == "source":
                continue
            capacity = state.capacities.get(conn.conn_id, conn.capacity_pps)
            move_pool[conn.conn_id] += capacity * dt
            available = state.zones[conn.from_zone].occupancy
            count = min(int(move_pool[conn.conn_id]), available)
            if count <= 0:
                continue
            move_pool[conn.conn_id] -= count
            if venue.zone(conn.to_zone).kind == "exit":
                state.record_exit_crossing(conn.conn_id, count, now=t, provenance="SIMULATED")
            else:
                state.record_crossing(conn.conn_id, count, now=t, provenance="SIMULATED")

        if t - last_publish >= thresholds.cycle_s - 1e-9:
            last_publish = t
            tick_out: TickOut = tick_engine.aggregate(state, now=t, dt=thresholds.cycle_s)
            state.drain_events()
            frames.append(tick_out.model_dump())

    replay_id = f"{scenario_id.lower()}-entry-surge" if scenario_id == "S2" else scenario_id.lower()
    return {
        "version": 1,
        "replay_id": replay_id,
        "venue_id": venue.venue_id,
        "scenario": scenario.id,
        "scenario_label": scenario.label,
        "seed": seed,
        "label": f"REPLAY / SIMULATED — {scenario.id} {scenario.label} (seed {seed})",
        "provenance": "SIMULATED",
        "dt_s": thresholds.cycle_s,
        "frames": frames,
    }


def list_replays(replay_dir: Path = REPLAY_DIR) -> list[dict[str, object]]:
    if not replay_dir.is_dir():
        return []
    items: list[dict[str, object]] = []
    for path in sorted(replay_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            items.append(
                {
                    "replay_id": data.get("replay_id", path.stem),
                    "filename": path.name,
                    "scenario": data.get("scenario"),
                    "seed": data.get("seed"),
                    "label": data.get("label", "REPLAY / SIMULATED"),
                    "frame_count": len(data.get("frames", [])),
                }
            )
        except (OSError, ValueError):
            continue
    return items


def load_replay_file(replay_id: str = "s2-entry-surge", replay_dir: Path = REPLAY_DIR) -> dict:
    safe_name = Path(replay_id).name
    if not safe_name.endswith(".json"):
        safe_name = f"{safe_name}.json"
    path = replay_dir / safe_name
    if not path.is_file():
        raise FileNotFoundError(f"replay {replay_id!r} not found")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("frames"), list) or not data["frames"]:
        raise ValueError(f"replay {replay_id!r} has no frames")
    return data


@dataclass
class ReplaySession:
    replay_id: str
    scenario: str
    seed: int
    label: str
    frames: list[dict]
    index: int = 0
    playing: bool = False

    def current_frame(self) -> dict:
        return self.frames[self.index]

    def step(self) -> bool:
        if self.index + 1 < len(self.frames):
            self.index += 1
            return True
        self.playing = False
        return False

    def reset(self) -> None:
        self.index = 0
        self.playing = False

    def describe(self) -> dict[str, object]:
        return {
            "active": True,
            "replay_id": self.replay_id,
            "scenario": self.scenario,
            "seed": self.seed,
            "label": self.label,
            "mode_label": "REPLAY / SIMULATED",
            "playing": self.playing,
            "index": self.index,
            "total_frames": len(self.frames),
            "t": self.current_frame().get("t", 0.0),
        }
