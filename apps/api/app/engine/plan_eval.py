from collections.abc import Mapping, Sequence

from app.config import DEFAULT_THRESHOLDS, LABELS, Thresholds
from app.engine import flow, staffing
from app.engine.staffing import DEFAULT_STAFF, needed_staff
from app.engine.state import VenueState
from app.schemas.plan import (
    PlanResultOut,
    QueueChangeOut,
    RouteLoadOut,
    StaffSuggestionOut,
)
from app.schemas.venue import Connection, Venue

PLAN_LABEL = "scenario for review under stated assumptions"


def project(
    venue: Venue,
    inflow_per_min: float,
    split: tuple[float, float],
    service_arrivals: Mapping[str, float] | None = None,
    staff: Mapping[str, int] | None = None,
    thresholds: Thresholds = DEFAULT_THRESHOLDS,
    *,
    capacities: Mapping[str, float] | None = None,
    staff_override: Mapping[str, int] | None = None,
    queues: Mapping[str, float] | None = None,
) -> PlanResultOut:
    """Projected route loads against assumed capacity, plus the plan difference."""
    exits: Sequence[Connection] = tuple(
        conn for conn in venue.connections if venue.zone(conn.to_zone).kind == "exit"
    )
    share_total = sum(split) or 1.0
    baseline_share = 1.0 / len(exits) if exits else 1.0

    loads: list[RouteLoadOut] = []
    baseline_flagged: set[str] = set()
    plan_flagged: set[str] = set()
    assumptions: dict[str, str] = {
        "plan_util_limit": LABELS["plan_util_limit"],
    }

    for index, conn in enumerate(exits):
        cap_pps = (capacities or {}).get(conn.conn_id, conn.capacity_pps)
        capacity_pm = cap_pps * 60
        baseline_load = inflow_per_min * baseline_share
        plan_load = inflow_per_min * (split[index] / share_total)
        baseline_util = baseline_load / capacity_pm if capacity_pm > 0 else float("inf")
        plan_util = plan_load / capacity_pm if capacity_pm > 0 else float("inf")
        if baseline_util > thresholds.plan_util_limit:
            baseline_flagged.add(conn.to_zone)
        if plan_util > thresholds.plan_util_limit:
            plan_flagged.add(conn.to_zone)
        cap_key = f"{conn.conn_id}.capacity_pps"
        cap_label = venue.assumptions.get(
            cap_key,
            f"ASSUMPTION — {cap_pps:.2f} people/s ({capacity_pm:.0f}/min) assumed throughput",
        )
        assumptions[cap_key] = cap_label
        loads.append(
            RouteLoadOut(
                conn_id=conn.conn_id,
                name=conn.name,
                to_zone=conn.to_zone,
                baseline_load_pm=baseline_load,
                plan_load_pm=plan_load,
                capacity_pm=capacity_pm,
                baseline_util=baseline_util,
                plan_util=plan_util,
                capacity_label=cap_label,
            )
        )

    suggested: list[StaffSuggestionOut] = []
    queue_changes: list[QueueChangeOut] = []
    for conn in venue.service_points():
        arrival = (service_arrivals or {}).get(conn.conn_id, 0.0)
        rate = conn.per_staff_rate_pm or 0.0
        current = (staff or {}).get(conn.conn_id, DEFAULT_STAFF)
        evaluated = (staff_override or {}).get(conn.conn_id, current)
        cap_pps = (capacities or {}).get(conn.conn_id, conn.capacity_pps)
        capacity_pm = max(0.0, cap_pps * 60)
        queue_len = max(0.0, (queues or {}).get(conn.conn_id, 0.0))

        baseline_fx = staffing.preview(arrival, current, rate, capacity_pm, queue_len)
        plan_fx = staffing.preview(arrival, evaluated, rate, capacity_pm, queue_len)
        needed = needed_staff(arrival, rate) if rate > 0 else 0

        for suffix, fallback in (
            (
                "capacity_pps",
                f"ASSUMPTION — {cap_pps:.2f} people/s ({capacity_pm:.0f}/min) throughput cap",
            ),
            ("per_staff_rate_pm", f"ASSUMPTION — {rate:.1f} people/min served per staff member"),
        ):
            key = f"{conn.conn_id}.{suffix}"
            assumptions[key] = venue.assumptions.get(key, fallback)

        suggested.append(
            StaffSuggestionOut(
                conn_id=conn.conn_id,
                name=conn.name,
                arrival_per_min=arrival,
                per_staff_rate_pm=max(rate, 0.01),
                current=current,
                needed=needed,
                delta=needed - current,
                evaluated_staff=evaluated,
                capacity_per_min=capacity_pm,
                baseline_service_pm=baseline_fx.service_per_min,
                projected_service_pm=plan_fx.service_per_min,
                baseline_growth_pm=baseline_fx.growth_per_min,
                projected_growth_pm=plan_fx.growth_per_min,
                capped_by_capacity=plan_fx.capped_by_capacity,
                label="suggestion for human review",
            )
        )
        queue_changes.append(
            QueueChangeOut(
                conn_id=conn.conn_id,
                name=conn.name,
                zone_id=conn.to_zone,
                queue=queue_len,
                arrival_per_min=arrival,
                capacity_per_min=capacity_pm,
                baseline_staff=current,
                plan_staff=evaluated,
                baseline_service_pm=baseline_fx.service_per_min,
                plan_service_pm=plan_fx.service_per_min,
                baseline_growth_pm=baseline_fx.growth_per_min,
                plan_growth_pm=plan_fx.growth_per_min,
                baseline_wait_s=baseline_fx.wait_s,
                plan_wait_s=plan_fx.wait_s,
                baseline_clear_s=baseline_fx.clear_s,
                plan_clear_s=plan_fx.clear_s,
                capped_by_capacity=plan_fx.capped_by_capacity,
            )
        )

    return PlanResultOut(
        label=PLAN_LABEL,
        provenance="SIMULATED",
        baseline_split=(baseline_share, 1.0 - baseline_share),
        plan_split=(split[0] / share_total, split[1] / share_total),
        route_loads=tuple(loads),
        baseline_attention=tuple(sorted(baseline_flagged)),
        plan_attention=tuple(sorted(plan_flagged)),
        newly_flagged=tuple(sorted(plan_flagged - baseline_flagged)),
        relieved=tuple(sorted(baseline_flagged - plan_flagged)),
        suggested_staff=tuple(suggested),
        queue_changes=tuple(queue_changes),
        assumptions=assumptions,
    )


def evaluate(
    state: VenueState,
    split: tuple[float, float] = (0.6, 0.4),
    thresholds: Thresholds | None = None,
    *,
    staff_override: Mapping[str, int] | None = None,
    inflow_per_min: float | None = None,
    service_arrivals: Mapping[str, float] | None = None,
) -> PlanResultOut:
    """Evaluate a plan on a clone of the current state; the live run is untouched."""
    config = thresholds or state.thresholds
    clone = state.clone()
    halls = [zone for zone in clone.venue.zones if zone.kind == "hall"]
    hall = halls[0] if halls else clone.venue.zones[0]
    computed_inflow = (
        inflow_per_min
        if inflow_per_min is not None
        else flow.window_count(
            clone.zones[hall.zone_id].arrivals, clone.t, config.imbalance_window_s
        )
        / config.imbalance_window_s
        * 60
    )
    computed_service_arrivals = {
        conn.conn_id: (
            service_arrivals[conn.conn_id]
            if service_arrivals and conn.conn_id in service_arrivals
            else (
                flow.window_count(
                    clone.zones[conn.to_zone].arrivals, clone.t, config.imbalance_window_s
                )
                / config.imbalance_window_s
                * 60
            )
        )
        for conn in clone.venue.service_points()
    }
    return project(
        clone.venue,
        computed_inflow,
        split,
        service_arrivals=computed_service_arrivals,
        staff=clone.staff,
        thresholds=config,
        capacities=clone.capacities,
        staff_override=staff_override,
        queues=clone.queue,
    )
