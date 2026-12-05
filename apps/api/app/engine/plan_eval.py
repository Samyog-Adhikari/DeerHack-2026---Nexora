from collections.abc import Mapping, Sequence

from app.config import DEFAULT_THRESHOLDS, Thresholds
from app.engine import flow
from app.engine.staffing import needed_staff
from app.engine.state import VenueState
from app.schemas.plan import (
    PlanResultOut,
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

    for index, conn in enumerate(exits):
        capacity_pm = conn.capacity_pps * 60
        baseline_load = inflow_per_min * baseline_share
        plan_load = inflow_per_min * (split[index] / share_total)
        baseline_util = baseline_load / capacity_pm if capacity_pm > 0 else float("inf")
        plan_util = plan_load / capacity_pm if capacity_pm > 0 else float("inf")
        if baseline_util > thresholds.plan_util_limit:
            baseline_flagged.add(conn.to_zone)
        if plan_util > thresholds.plan_util_limit:
            plan_flagged.add(conn.to_zone)
        loads.append(
            RouteLoadOut(
                conn_id=conn.conn_id,
                name=conn.name,
                baseline_load_pm=baseline_load,
                plan_load_pm=plan_load,
                capacity_pm=capacity_pm,
                baseline_util=baseline_util,
                plan_util=plan_util,
            )
        )

    suggested: list[StaffSuggestionOut] = []
    for conn in venue.service_points():
        arrival = (service_arrivals or {}).get(conn.conn_id, 0.0)
        rate = conn.per_staff_rate_pm or 0.0
        current = (staff or {}).get(conn.conn_id, 3)
        suggested.append(
            StaffSuggestionOut(
                conn_id=conn.conn_id,
                name=conn.name,
                arrival_per_min=arrival,
                per_staff_rate_pm=max(rate, 0.01),
                current=current,
                needed=needed_staff(arrival, rate) if rate > 0 else 0,
            )
        )

    return PlanResultOut(
        label=PLAN_LABEL,
        baseline_split=(baseline_share, 1.0 - baseline_share),
        plan_split=(split[0] / share_total, split[1] / share_total),
        route_loads=tuple(loads),
        newly_flagged=tuple(sorted(plan_flagged - baseline_flagged)),
        relieved=tuple(sorted(baseline_flagged - plan_flagged)),
        suggested_staff=tuple(suggested),
    )


def evaluate(
    state: VenueState,
    split: tuple[float, float] = (0.5, 0.5),
    thresholds: Thresholds | None = None,
) -> PlanResultOut:
    """Evaluate a plan on a clone of the current state; the live run is untouched."""
    config = thresholds or state.thresholds
    clone = state.clone()
    halls = [zone for zone in clone.venue.zones if zone.kind == "hall"]
    hall = halls[0] if halls else clone.venue.zones[0]
    inflow = (
        flow.window_count(clone.zones[hall.zone_id].arrivals, clone.t, config.imbalance_window_s)
        / config.imbalance_window_s
        * 60
    )
    service_arrivals = {
        conn.conn_id: flow.window_count(
            clone.zones[conn.to_zone].arrivals, clone.t, config.imbalance_window_s
        )
        / config.imbalance_window_s
        * 60
        for conn in clone.venue.service_points()
    }
    return project(
        clone.venue,
        inflow,
        split,
        service_arrivals=service_arrivals,
        staff=clone.staff,
        thresholds=config,
    )
