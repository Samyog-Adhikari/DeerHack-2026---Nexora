import copy
from collections import deque
from dataclasses import dataclass, field
from typing import Literal

from app.config import DEFAULT_THRESHOLDS, Thresholds
from app.engine.attention import AttentionState
from app.schemas.events import EngineEventOut
from app.schemas.venue import Venue

Provenance = Literal["MEASURED", "ESTIMATED", "SIMULATED"]
Quality = Literal["valid", "suspect", "stale"]

BOUNDARY_KINDS = frozenset({"source", "exit"})


@dataclass
class DoorCounts:
    """Crossing counts through one boundary connection."""

    in_total: int = 0
    out_total: int = 0
    in_events: deque[tuple[float, int]] = field(default_factory=deque)
    out_events: deque[tuple[float, int]] = field(default_factory=deque)


@dataclass
class ZoneRuntime:
    """Mutable per-zone state. Everything published from it is labelled."""

    occupancy: int = 0
    arrivals: deque[tuple[float, int]] = field(default_factory=deque)
    departures: deque[tuple[float, int]] = field(default_factory=deque)
    growth: deque[int] = field(default_factory=deque)
    attention: AttentionState = field(default_factory=AttentionState)
    last_update: float = 0.0
    last_sample: float = 0.0
    provenance: Provenance = "SIMULATED"
    quality: Quality = "valid"


@dataclass
class VenueState:
    """One venue's running state. The engine mutates only this object."""

    venue: Venue
    thresholds: Thresholds = DEFAULT_THRESHOLDS
    t: float = 0.0
    zones: dict[str, ZoneRuntime] = field(default_factory=dict)
    queue: dict[str, float] = field(default_factory=dict)
    staff: dict[str, int] = field(default_factory=dict)
    capacities: dict[str, float] = field(default_factory=dict)
    doors: dict[str, DoorCounts] = field(default_factory=dict)
    zone_sources: dict[str, str] = field(default_factory=dict)
    faults: dict[str, float] = field(default_factory=dict)
    events: list[EngineEventOut] = field(default_factory=list)
    entered: int = 0
    exited: int = 0
    scenario: str | None = None

    @classmethod
    def from_venue(cls, venue: Venue, thresholds: Thresholds = DEFAULT_THRESHOLDS) -> "VenueState":
        state = cls(venue=venue, thresholds=thresholds)
        state.zones = {zone.zone_id: ZoneRuntime() for zone in venue.zones}
        state.doors = {conn.conn_id: DoorCounts() for conn in venue.connections}
        state.capacities = {conn.conn_id: conn.capacity_pps for conn in venue.connections}
        for conn in venue.connections:
            if conn.is_service_point:
                state.queue[conn.conn_id] = 0.0
                state.staff.setdefault(conn.conn_id, 3)
        return state

    def clone(self) -> "VenueState":
        """Independent copy, so plan evaluation never touches the live run."""
        return copy.deepcopy(self)

    # ------------------------------------------------------------------ views

    def total_occupancy(self) -> int:
        """People inside the venue: boundary zones do not hold them."""
        return sum(
            runtime.occupancy
            for zone_id, runtime in self.zones.items()
            if self.venue.zone(zone_id).kind not in BOUNDARY_KINDS
        )

    def age_of(self, zone_id: str) -> float:
        return max(0.0, self.t - self.zones[zone_id].last_update)

    # --------------------------------------------------------------- updates

    def record_crossing(
        self,
        conn_id: str,
        count: int = 1,
        now: float | None = None,
        provenance: Provenance | None = None,
    ) -> None:
        """Apply one connection crossing. Entering and leaving are boundary only."""
        if count <= 0:
            return
        conn = self.venue.connection(conn_id)
        at = self.t if now is None else now
        source = provenance or self._provenance_for(conn_id)

        from_zone = self.venue.zone(conn.from_zone)
        to_zone = self.venue.zone(conn.to_zone)
        from_runtime = self.zones[conn.from_zone]
        to_runtime = self.zones[conn.to_zone]

        if from_zone.kind == "source":
            self.entered += count
        else:
            from_runtime.occupancy = max(0, from_runtime.occupancy - count)

        if to_zone.kind == "exit":
            self.exited += count
        else:
            to_runtime.occupancy += count

        from_runtime.departures.append((at, count))
        to_runtime.arrivals.append((at, count))
        for runtime in (from_runtime, to_runtime):
            runtime.last_update = at
            runtime.provenance = source

        if from_zone.kind == "source":
            door = self.doors[conn_id]
            door.in_total += count
            door.in_events.append((at, count))

    def record_exit_crossing(
        self,
        conn_id: str,
        count: int = 1,
        now: float | None = None,
        provenance: Provenance | None = None,
    ) -> None:
        """Record a crossing that leaves through an exit connection."""
        self.record_crossing(conn_id, count, now, provenance)
        conn = self.venue.connection(conn_id)
        if self.venue.zone(conn.to_zone).kind == "exit":
            door = self.doors[conn_id]
            door.out_total += count
            door.out_events.append((self.t if now is None else now, count))

    def record_reverse_crossing(
        self,
        conn_id: str,
        count: int = 1,
        now: float | None = None,
        provenance: Provenance | None = None,
    ) -> None:
        """Apply a crossing in the opposite direction (someone came back).

        Used by hardware counters whose second sensor sees a person returning.
        Boundary totals move with it, so conservation still holds.
        """
        if count <= 0:
            return
        conn = self.venue.connection(conn_id)
        at = self.t if now is None else now
        source = provenance or self._provenance_for(conn_id)
        from_zone = self.venue.zone(conn.from_zone)
        to_zone = self.venue.zone(conn.to_zone)
        from_runtime = self.zones[conn.from_zone]
        to_runtime = self.zones[conn.to_zone]

        if to_zone.kind == "exit":
            self.exited = max(0, self.exited - count)
        else:
            count = min(count, to_runtime.occupancy)
            if count <= 0:
                return
            to_runtime.occupancy -= count

        if from_zone.kind == "source":
            self.entered = max(0, self.entered - count)
        else:
            from_runtime.occupancy += count

        to_runtime.departures.append((at, count))
        from_runtime.arrivals.append((at, count))
        for runtime in (from_runtime, to_runtime):
            runtime.last_update = at
            runtime.provenance = source

    def set_capacity(self, conn_id: str, capacity_pps: float, now: float | None = None) -> None:
        value = max(0.0, capacity_pps)
        old = self.capacities.get(conn_id, 0.0)
        self.capacities[conn_id] = value
        if abs(old - value) > 1e-9:
            self.emit(
                "capacity_changed",
                f"{self.venue.connection(conn_id).name} capacity {old:.2f} -> {value:.2f} people/s",
                now,
                {"conn_id": conn_id, "old": old, "new": value},
            )

    def set_staff(self, conn_id: str, staff: int) -> None:
        self.staff[conn_id] = max(0, int(staff))

    def start_scenario(self, scenario: str, now: float | None = None) -> None:
        self.scenario = scenario
        self.emit("scenario_started", f"Scenario {scenario} started", now, {"scenario": scenario})

    def set_zone_source(self, zone_id: str, source: str) -> None:
        self.venue.zone(zone_id)
        self.zone_sources[zone_id] = source

    def mark_fault(self, conn_id: str, faulted: bool, now: float | None = None) -> None:
        at = self.t if now is None else now
        name = self.venue.connection(conn_id).name
        if faulted:
            if conn_id in self.faults:
                return
            self.faults[conn_id] = at
            self.emit("source_fault", f"{name} stopped reporting", at, {"conn_id": conn_id})
        else:
            if conn_id not in self.faults:
                return
            self.faults.pop(conn_id, None)
            self.emit("source_recovered", f"{name} reporting again", at, {"conn_id": conn_id})

    def faulted_zones(self) -> frozenset[str]:
        zones: set[str] = set()
        for conn_id in self.faults:
            conn = self.venue.connection(conn_id)
            zones.add(conn.to_zone)
        return frozenset(zones)

    def set_quality(self, zone_id: str, quality: Quality) -> None:
        self.zones[zone_id].quality = quality

    # ----------------------------------------------------------------- events

    def emit(
        self,
        kind: str,
        message: str,
        now: float | None = None,
        details: dict[str, object] | None = None,
        zone_id: str | None = None,
    ) -> None:
        self.events.append(
            EngineEventOut(
                t=self.t if now is None else now,
                kind=kind,  # type: ignore[arg-type]
                zone_id=zone_id,
                message=message,
                details=details or {},
            )
        )

    def drain_events(self) -> tuple[EngineEventOut, ...]:
        drained = tuple(self.events)
        self.events.clear()
        return drained

    # ------------------------------------------------------------------ utils

    def _provenance_for(self, conn_id: str) -> Provenance:
        conn = self.venue.connection(conn_id)
        source = self.zone_sources.get(conn.to_zone, "simulator")
        if source.startswith("hardware"):
            return "MEASURED"
        if source.startswith("phone"):
            return "ESTIMATED"
        return "SIMULATED"


def zone_provenance(state: VenueState, zone_id: str) -> Provenance:
    source = state.zone_sources.get(zone_id, "simulator")
    if source.startswith("hardware"):
        return "MEASURED"
    if source.startswith("phone"):
        return "ESTIMATED"
    return "SIMULATED"
