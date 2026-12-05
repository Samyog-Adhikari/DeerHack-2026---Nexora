"""Deterministic demo runtime: one task, one writer, engine does the maths.

The runtime never computes densities, queues or indicators itself. It turns a
scenario into connection crossings and asks `app.engine.tick` for the state.
Everything it produces is SIMULATED, and it never writes a MEASURED value.
"""

from __future__ import annotations

import asyncio
import time
from contextlib import suppress

from app.config import DEFAULT_THRESHOLDS, Thresholds
from app.engine import tick as tick_engine
from app.engine.state import VenueState
from app.schemas.venue import Venue
from app.schemas.zone_state import TickOut
from app.sim.participants import ParticipantRegistry
from app.sim.replay import ReplaySession, load_replay_file
from app.sim.scenarios import SCENARIOS
from app.store.sqlite import SqliteStore
from app.stream.hub import Hub


class VenueRuntime:
    TICK_S = 0.1
    FRAME_EVERY_S = 0.2
    STATE_EVERY_S = 1.0
    SNAPSHOT_EVERY_S = 5.0
    MAX_PARTICLES = 60

    def __init__(
        self,
        venue: Venue,
        store: SqliteStore,
        hub: Hub,
        event_id: str,
        thresholds: Thresholds = DEFAULT_THRESHOLDS,
        participants: ParticipantRegistry | None = None,
    ) -> None:
        self.venue = venue
        self.store = store
        self.hub = hub
        self.event_id = event_id
        self.thresholds = thresholds
        self.participants = participants or ParticipantRegistry()
        self.lock = asyncio.Lock()
        self._task: asyncio.Task[None] | None = None
        self.speed = 1.0
        self.replay: ReplaySession | None = None
        self._replay_accum = 0.0
        self._reset("S1")
        self.latest: TickOut = tick_engine.aggregate(self.state, now=0.0, emit_events=False)
        self.state.drain_events()

    # ------------------------------------------------------------ lifecycle

    async def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._task = asyncio.create_task(self._loop(), name="sajak-runtime")

    async def stop(self) -> None:
        task, self._task = self._task, None
        if task is None:
            return
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

    async def _loop(self) -> None:
        heartbeat = 0
        while True:
            await asyncio.sleep(self.TICK_S)
            async with self.lock:
                if self.replay is not None:
                    if self.replay.playing:
                        self._replay_accum += self.TICK_S * self.speed
                        if self._replay_accum >= 1.0:
                            self._replay_accum = 0.0
                            advanced = self.replay.step()
                            self.latest = TickOut(**self.replay.current_frame())
                            await self.hub.broadcast({"type": "state", **self.state_payload()})
                            if not advanced:
                                await self.hub.broadcast(
                                    {
                                        "type": "event",
                                        "event": {
                                            "t": self.latest.t,
                                            "kind": "sim_control",
                                            "message": "REPLAY / SIMULATED reached end of session",
                                            "details": {"replay_id": self.replay.replay_id},
                                        },
                                    }
                                )
                        heartbeat = 0
                    else:
                        heartbeat += 1
                        if heartbeat >= int(self.STATE_EVERY_S / self.TICK_S):
                            heartbeat = 0
                            await self.hub.broadcast({"type": "state", **self.state_payload()})
                elif self.status == "running":
                    await self._step(self.TICK_S * self.speed)
                    heartbeat = 0
                else:
                    # Paused values are frozen, not stale: keep sending the same
                    # state so the client can say PAUSED instead of "no data".
                    heartbeat += 1
                    if heartbeat >= int(self.STATE_EVERY_S / self.TICK_S):
                        heartbeat = 0
                        await self.hub.broadcast({"type": "state", **self.state_payload()})

    # --------------------------------------------------------------- state

    def _reset(self, scenario_id: str) -> None:
        scenario = SCENARIOS[scenario_id]
        self.state = VenueState.from_venue(self.venue, self.thresholds)
        self.scenario = scenario
        self.t = 0.0
        self.status = "running"
        self._entry_pool = 0.0
        self._move_pool: dict[str, float] = {conn.conn_id: 0.0 for conn in self.venue.connections}
        self._last_state = -1e9
        self._last_frame = -1e9
        self._last_snapshot = 0.0
        for conn_id, capacity in scenario.capacity:
            self.state.set_capacity(conn_id, capacity, now=0.0)
        self.state.drain_events()
        self.state.start_scenario(scenario.id, now=0.0)

    def describe(self) -> dict[str, object]:
        if self.replay is not None:
            return {
                "event_id": self.event_id,
                "venue_id": self.venue.venue_id,
                "scenario": self.replay.scenario,
                "scenario_label": self.replay.label,
                "status": "running" if self.replay.playing else "paused",
                "speed": self.speed,
                "t": self.replay.current_frame().get("t", 0.0),
                "subscribers": self.hub.count,
                "provenance": "SIMULATED",
                "mode": "REPLAY",
                "replay": self.replay.describe(),
            }
        return {
            "event_id": self.event_id,
            "venue_id": self.venue.venue_id,
            "scenario": self.scenario.id,
            "scenario_label": self.scenario.label,
            "status": self.status,
            "speed": self.speed,
            "t": self.t,
            "subscribers": self.hub.count,
            "provenance": "SIMULATED",
            "mode": "SIMULATED",
            "replay": None,
        }

    def state_payload(self, tick: TickOut | None = None) -> dict[str, object]:
        body = (tick or self.latest).model_dump()
        body["simulator"] = self.describe()
        return body

    # -------------------------------------------------------------- stepping

    async def _step(self, dt: float) -> None:
        self.t += dt
        self._inject(dt)
        if self.t - self._last_state >= self.STATE_EVERY_S:
            await self._publish_state()
        if self.t - self._last_frame >= self.FRAME_EVERY_S:
            await self._publish_frame()

    def _inject(self, dt: float) -> None:
        # A hardware source replaces the simulated entrance: the simulator must
        # never be able to produce MEASURED data for the same zone.
        if self.state.zone_sources.get("ENT", "simulator") == "simulator":
            self._entry_pool += self.scenario.entry_per_min(self.t) / 60.0 * dt
            count = int(self._entry_pool)
            if count:
                self._entry_pool -= count
                self.state.record_crossing("door1", count, now=self.t, provenance="SIMULATED")

        for conn in self.venue.connections:
            if self.venue.zone(conn.from_zone).kind != "source":
                self._advance(conn.conn_id, dt)

    def _advance(self, conn_id: str, dt: float) -> None:
        conn = self.venue.connection(conn_id)
        capacity = self.state.capacities.get(conn_id, conn.capacity_pps)
        self._move_pool[conn_id] = self._move_pool.get(conn_id, 0.0) + capacity * dt
        from_zone = self.venue.zone(conn.from_zone)
        available = self.state.zones[from_zone.zone_id].occupancy
        count = min(int(self._move_pool[conn_id]), available)
        if count <= 0:
            return
        self._move_pool[conn_id] -= count
        if self.venue.zone(conn.to_zone).kind == "exit":
            self.state.record_exit_crossing(conn_id, count, now=self.t, provenance="SIMULATED")
        else:
            self.state.record_crossing(conn_id, count, now=self.t, provenance="SIMULATED")

    # ------------------------------------------------------------- publishing

    async def _publish_state(self) -> None:
        tick = tick_engine.aggregate(self.state, now=self.t)
        self.latest = tick
        for event in self.state.drain_events():
            self.store.audit(
                t=event.t,
                actor="engine",
                action=event.kind,
                venue_id=self.venue.venue_id,
                event_id=self.event_id,
                details={"zone_id": event.zone_id, **event.details},
            )
            await self.hub.broadcast({"type": "event", "event": event.model_dump()})
        if self.t - self._last_snapshot >= self.SNAPSHOT_EVERY_S:
            self.store.insert_snapshot(
                event_id=self.event_id,
                t=round(self.t, 3),
                zones=[zone.model_dump() for zone in tick.zones],
            )
            self._last_snapshot = self.t
        self._last_state = self.t
        await self.hub.broadcast({"type": "state", **self.state_payload(tick)})

    async def _publish_frame(self) -> None:
        self._last_frame = self.t
        await self.hub.broadcast(
            {
                "type": "frame",
                "t": round(self.t, 3),
                "provenance": "SIMULATED",
                "zones": [
                    {"zone_id": zone.zone_id, "occupancy": zone.occupancy}
                    for zone in self.latest.zones
                ],
                "set_a": list(self.latest.set_a),
                "set_u": list(self.latest.set_u),
                "particles": self._particles(),
            }
        )

    def _particles(self) -> list[dict[str, object]]:
        particles: list[dict[str, object]] = []
        for zone in self.venue.zones:
            if zone.kind in {"source", "exit"}:
                continue
            occupancy = self.state.zones[zone.zone_id].occupancy
            visible = min(occupancy, 12)
            for index in range(visible):
                if len(particles) >= self.MAX_PARTICLES:
                    return particles
                particles.append(
                    {
                        "zone_id": zone.zone_id,
                        "x": round(zone.layout.x + (index % 4 + 0.5) * zone.layout.w / 4, 3),
                        "y": round(zone.layout.y + (index // 4 + 0.5) * zone.layout.h / 3, 3),
                        "provenance": "SIMULATED",
                    }
                )
        for idx, session in enumerate(self.participants.list_active()):
            if len(particles) >= self.MAX_PARTICLES:
                break
            zone = self.venue.zone(session.zone_id)
            particles.append(
                {
                    "zone_id": session.zone_id,
                    "x": round(zone.layout.x + ((idx % 3) + 0.5) * zone.layout.w / 3, 3),
                    "y": round(zone.layout.y + 0.5 * zone.layout.h, 3),
                    "provenance": "SIMULATED",
                    "participant_id": session.participant_id,
                }
            )
        return particles

    # -------------------------------------------------------------- commands

    async def set_scenario(self, scenario_id: str) -> dict[str, object]:
        if scenario_id not in SCENARIOS:
            raise KeyError(scenario_id)
        async with self.lock:
            self.replay = None
            speed = self.speed
            self._reset(scenario_id)
            self.speed = speed
            self.store.audit(
                t=self.t,
                actor="operator",
                action="scenario_started",
                venue_id=self.venue.venue_id,
                event_id=self.event_id,
                details={"scenario": scenario_id, "seed": 0},
            )
            await self.hub.broadcast(
                {
                    "type": "event",
                    "event": {
                        "t": self.t,
                        "kind": "scenario_started",
                        "message": f"Scenario {scenario_id} started",
                        "details": {"scenario": scenario_id},
                    },
                }
            )
            await self._publish_state()
            return self.describe()

    async def control(self, action: str, speed: float | None = None) -> dict[str, object]:
        async with self.lock:
            if action == "start":
                self.status = "running"
            elif action == "pause":
                self.status = "paused"
            elif action == "reset":
                current = self.scenario.id
                self._reset(current)
            elif action == "speed":
                if speed is None:
                    raise KeyError(action)
            else:
                raise KeyError(action)
            if speed is not None:
                self.speed = speed
            self.store.audit(
                t=self.t,
                actor="operator",
                action=f"sim_{action}",
                venue_id=self.venue.venue_id,
                event_id=self.event_id,
                details={"speed": self.speed},
            )
            await self.hub.broadcast(
                {
                    "type": "event",
                    "event": {
                        "t": self.t,
                        "kind": "sim_control",
                        "message": f"Simulator {action} at {self.speed}x",
                        "details": {"action": action, "speed": self.speed},
                    },
                }
            )
            return self.describe()

    async def set_speed(self, speed: float) -> dict[str, object]:
        return await self.control("speed", speed)

    async def set_capacity(self, conn_id: str, capacity_pps: float) -> dict[str, object]:
        async with self.lock:
            self.state.set_capacity(conn_id, capacity_pps, now=self.t)
            self.store.audit(
                t=self.t,
                actor="operator",
                action="capacity_changed",
                venue_id=self.venue.venue_id,
                event_id=self.event_id,
                details={"conn_id": conn_id, "capacity_pps": capacity_pps},
            )
            await self._publish_state()
            return {
                "conn_id": conn_id,
                "capacity_pps": self.state.capacities[conn_id],
                "t": self.t,
            }

    async def publish(self) -> None:
        """Publish the current state after an external input (hardware packet)."""
        async with self.lock:
            await self._publish_state()

    async def set_staff(self, conn_id: str, staff: int) -> dict[str, object]:
        async with self.lock:
            self.state.set_staff(conn_id, staff)
            self.store.audit(
                t=self.t,
                actor="operator",
                action="staff_changed",
                venue_id=self.venue.venue_id,
                event_id=self.event_id,
                details={"conn_id": conn_id, "staff": staff},
            )
            await self._publish_state()
            return {"conn_id": conn_id, "staff": self.state.staff[conn_id], "t": self.t}

    async def load_replay(self, replay_id: str = "s2-entry-surge") -> dict[str, object]:
        data = load_replay_file(replay_id)
        async with self.lock:
            self.replay = ReplaySession(
                replay_id=str(data.get("replay_id", replay_id)),
                scenario=str(data.get("scenario", "S2")),
                seed=int(data.get("seed", 42)),
                label=str(data.get("label", "REPLAY / SIMULATED")),
                frames=list(data["frames"]),
                index=0,
                playing=False,
            )
            self._replay_accum = 0.0
            self.latest = TickOut(**self.replay.current_frame())
            self.store.audit(
                t=self.latest.t,
                actor="operator",
                action="replay_loaded",
                venue_id=self.venue.venue_id,
                event_id=self.event_id,
                details={"replay_id": self.replay.replay_id, "seed": self.replay.seed},
            )
            await self.hub.broadcast(
                {
                    "type": "event",
                    "event": {
                        "t": self.latest.t,
                        "kind": "sim_control",
                        "message": f"REPLAY / SIMULATED loaded: {self.replay.replay_id}",
                        "details": {"replay_id": self.replay.replay_id},
                    },
                }
            )
            await self.hub.broadcast({"type": "state", **self.state_payload()})
            return self.describe()

    async def control_replay(self, action: str) -> dict[str, object]:
        async with self.lock:
            if self.replay is None:
                raise RuntimeError("no replay loaded")
            if action == "play":
                self.replay.playing = True
            elif action == "pause":
                self.replay.playing = False
            elif action == "reset":
                self.replay.reset()
                self._replay_accum = 0.0
            elif action == "step":
                self.replay.playing = False
                self.replay.step()
            elif action == "exit":
                self.replay = None
                self.latest = tick_engine.aggregate(self.state, now=self.t, emit_events=False)
                await self.hub.broadcast({"type": "state", **self.state_payload()})
                return self.describe()
            else:
                raise KeyError(action)
            self.latest = TickOut(**self.replay.current_frame())
            await self.hub.broadcast({"type": "state", **self.state_payload()})
            return self.describe()

    async def channels(self) -> list[str]:
        """Placeholder for later participant sessions; no join page is wired yet."""
        return []

    async def status_payload(self) -> dict[str, object]:
        async with self.lock:
            tick = self.latest
            return {
                "simulator": self.describe(),
                "data_sources": [source.model_dump() for source in tick.sources],
                "integrity": tick.integrity.model_dump(),
                "zones_measured": sum(1 for zone in tick.zones if zone.provenance == "MEASURED"),
                "started_at": time.time() - self.t,
            }
