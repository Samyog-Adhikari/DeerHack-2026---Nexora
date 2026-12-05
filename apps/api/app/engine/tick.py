from app.config import DEFAULT_THRESHOLDS, Thresholds
from app.engine import attention, conservation, flow, indicators, staffing
from app.engine import queue as queue_engine
from app.engine.state import VenueState, zone_provenance
from app.schemas.zone_state import (
    DoorCountOut,
    IntegrityOut,
    QueuePointOut,
    SourceStatusOut,
    TickOut,
    ZoneStateOut,
)

DEFAULT_STAFF = 3


def aggregate(
    state: VenueState,
    now: float | None = None,
    dt: float | None = None,
    thresholds: Thresholds | None = None,
    emit_events: bool = True,
) -> TickOut:
    """One aggregation cycle: label every zone, set A and U, queue, doors, integrity."""
    config = thresholds or state.thresholds or DEFAULT_THRESHOLDS
    at = state.t if now is None else now
    state.t = at
    step = config.cycle_s if dt is None else dt

    # Simulated zones publish on every cycle; hardware zones only when a packet
    # arrives, so a silent device turns grey after the stale limit.
    for zone_id, runtime in state.zones.items():
        if state.zone_sources.get(zone_id, "simulator") == "simulator":
            runtime.last_update = at

    horizon = max(config.imbalance_window_s, config.growth_window_s) * 2
    for runtime in state.zones.values():
        flow.prune(runtime.arrivals, at, horizon)
        flow.prune(runtime.departures, at, horizon)

    for runtime in state.zones.values():
        if at - runtime.last_sample >= config.growth_window_s - 1e-9:
            runtime.growth.append(runtime.occupancy)
            runtime.last_sample = at
            while len(runtime.growth) > config.growth_windows + 2:
                runtime.growth.popleft()

    service_by_zone = {conn.to_zone: conn for conn in state.venue.service_points()}
    service_rate_by_zone: dict[str, float] = {}

    # Queue evolution and the queue panel, one entry per service point.
    queue_points: list[QueuePointOut] = []
    for conn in state.venue.service_points():
        arrivals_30 = flow.window_count(
            state.zones[conn.to_zone].arrivals, at, config.imbalance_window_s
        )
        arrival_per_min = flow.rate_per_min(arrivals_30, config.imbalance_window_s)
        capacity_per_min = state.capacities.get(conn.conn_id, conn.capacity_pps) * 60
        staff = state.staff.get(conn.conn_id, DEFAULT_STAFF)
        per_staff = conn.per_staff_rate_pm or 0.0

        previous_queue = state.queue.get(conn.conn_id, 0.0)
        service_per_min = queue_engine.service_rate_per_min(staff, per_staff, capacity_per_min)
        next_queue = queue_engine.step(previous_queue, arrival_per_min, service_per_min, step)
        state.queue[conn.conn_id] = next_queue
        model = queue_engine.model(next_queue, arrival_per_min, staff, per_staff, capacity_per_min)
        service_rate_by_zone[conn.to_zone] = model.service_per_min

        zone = state.venue.zone(conn.to_zone)
        if zone.kind == "waiting":
            state.zones[zone.zone_id].occupancy = round(next_queue)

        series = flow.window_sum_series(
            state.zones[conn.to_zone].arrivals,
            at,
            config.rising_window_s,
            config.rising_windows,
        )
        queue_points.append(
            QueuePointOut(
                conn_id=conn.conn_id,
                name=conn.name,
                zone_id=conn.to_zone,
                arrival_per_min=arrival_per_min,
                service_per_min=model.service_per_min,
                capacity_per_min=capacity_per_min,
                growth_per_min=model.growth_per_min,
                queue=next_queue,
                wait_s=model.wait_s,
                clear_s=model.clear_s,
                staff=staff,
                per_staff_rate_pm=per_staff,
                needed_staff=staffing.needed_staff(arrival_per_min, per_staff),
                rising=flow.rising(series),
                waiting_occupancy=round(next_queue) if zone.kind == "waiting" else 0,
                provenance="SIMULATED",
            )
        )

    faulted = state.faulted_zones()
    zone_states: list[ZoneStateOut] = []
    set_a: list[str] = []
    set_u: list[str] = []

    for zone in state.venue.zones:
        runtime = state.zones[zone.zone_id]
        arrivals_30 = flow.window_count(runtime.arrivals, at, config.imbalance_window_s)
        departures_30 = flow.window_count(runtime.departures, at, config.imbalance_window_s)
        density = flow.density(runtime.occupancy, zone.area_m2)
        service = service_by_zone.get(zone.zone_id)
        queue_at = round(state.queue.get(service.conn_id, 0.0)) if service else 0
        service_per_min = service_rate_by_zone.get(zone.zone_id, 0.0)
        service_30s = round(service_per_min / 60.0 * config.imbalance_window_s)

        fired = indicators.evaluate(
            indicators.IndicatorInputs(
                growth_samples=tuple(runtime.growth),
                density=density,
                reference_density=zone.reference_density,
                arrivals_30s=arrivals_30,
                departures_30s=departures_30,
                queue=queue_at,
                queue_limit=service.queue_limit if service else 0,
                service_30s=service_30s,
            ),
            config,
        )

        previous = runtime.attention
        current = attention.update(previous, fired, at, config)
        runtime.attention = current

        age = state.age_of(zone.zone_id)
        unmeasured = zone.zone_id in faulted or age > config.stale_limit_s

        if emit_events and attention.transitioned(previous, current):
            if current.in_a:
                state.emit(
                    "flag_raised",
                    f"{zone.name} joined the attention set",
                    at,
                    {"zone_id": zone.zone_id, "indicators": list(fired)},
                    zone_id=zone.zone_id,
                )
            else:
                cleared_after = f"{config.attention_clear_s:.0f} s"
                state.emit(
                    "flag_cleared",
                    f"{zone.name} left the attention set after {cleared_after} all-clear",
                    at,
                    {"zone_id": zone.zone_id},
                    zone_id=zone.zone_id,
                )

        if current.in_a:
            set_a.append(zone.zone_id)
        if unmeasured:
            set_u.append(zone.zone_id)

        zone_states.append(
            ZoneStateOut(
                zone_id=zone.zone_id,
                name=zone.name,
                occupancy=round(runtime.occupancy),
                density=density,
                reference_density=zone.reference_density,
                arrivals_30s=arrivals_30,
                departures_30s=departures_30,
                queue=queue_at,
                wait_s=None,
                clear_s=None,
                indicators=fired,
                in_attention=current.in_a,
                in_unmeasured=unmeasured,
                provenance=zone_provenance(state, zone.zone_id),
                age_s=age,
                quality="stale" if unmeasured else "valid",
            )
        )

    total = state.total_occupancy()
    integrity = conservation.check(0, total, state.entered, state.exited)
    if not integrity.ok and emit_events:
        state.emit(
            "integrity_violation",
            f"Conservation check failed: {integrity.described}",
            at,
        )

    doors = _doors(state, at, config)
    sources = _sources(state, at)

    return TickOut(
        t=at,
        venue_total=total,
        zones=tuple(zone_states),
        set_a=tuple(set_a),
        set_u=tuple(set_u),
        queue=tuple(queue_points),
        doors=doors,
        sources=sources,
        integrity=IntegrityOut(
            ok=integrity.ok,
            delta=float(integrity.delta),
            entered=state.entered,
            exited=state.exited,
        ),
    )


def _doors(state: VenueState, at: float, config: Thresholds) -> tuple[DoorCountOut, ...]:
    counts: list[DoorCountOut] = []
    for conn in state.venue.boundary_connections():
        door = state.doors[conn.conn_id]
        inbound = state.venue.zone(conn.from_zone).kind == "source"
        counts.append(
            DoorCountOut(
                conn_id=conn.conn_id,
                name=conn.name,
                direction="in" if inbound else "out",
                in_total=door.in_total,
                out_total=door.out_total,
                in_30s=flow.window_count(door.in_events, at, config.imbalance_window_s),
                out_30s=flow.window_count(door.out_events, at, config.imbalance_window_s),
                provenance=zone_provenance(state, conn.from_zone),
                age_s=state.age_of(conn.from_zone),
            )
        )
    return tuple(counts)


def _sources(state: VenueState, at: float) -> tuple[SourceStatusOut, ...]:
    statuses: list[SourceStatusOut] = [
        SourceStatusOut(
            id="simulator",
            label="Venue simulator",
            provenance="SIMULATED",
            link="ok",
            age_s=0.2,
        )
    ]

    hardware = [
        (zone_id, source)
        for zone_id, source in state.zone_sources.items()
        if source.startswith("hardware")
    ]
    for zone_id, source in sorted(hardware):
        faulted = any(
            state.venue.connection(conn_id).to_zone == zone_id for conn_id in state.faults
        )
        statuses.append(
            SourceStatusOut(
                id=source,
                label=f"{state.venue.zone(zone_id).name} counter ({source})",
                provenance="MEASURED",
                link="fault" if faulted else "ok",
                age_s=state.age_of(zone_id),
            )
        )

    phones = [zone for zone, source in state.zone_sources.items() if source.startswith("phone")]
    if phones:
        statuses.append(
            SourceStatusOut(
                id="phones",
                label="Opted-in phones",
                provenance="ESTIMATED",
                link="ok",
                age_s=min(state.age_of(zone) for zone in phones),
            )
        )
    return tuple(statuses)
