from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ZoneKind = Literal["source", "hall", "queue", "corridor", "exit", "waiting"]

ALLOWED_KINDS: frozenset[str] = frozenset(
    {"source", "hall", "queue", "corridor", "exit", "waiting"}
)


class ZoneLayout(BaseModel):
    """Schematic position for the radar, in venue units."""

    x: float
    y: float
    w: float = Field(gt=0)
    h: float = Field(gt=0)


class Zone(BaseModel):
    zone_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    kind: ZoneKind
    area_m2: float = Field(gt=0)
    reference_density: float = Field(gt=0)
    jam_density: float = Field(gt=0)
    layout: ZoneLayout
    geo_polygon: dict[str, object] | None = None
    is_service_point: bool = False


class Connection(BaseModel):
    conn_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    from_zone: str = Field(min_length=1)
    to_zone: str = Field(min_length=1)
    capacity_pps: float = Field(ge=0)
    length_m: float = Field(gt=0)
    per_staff_rate_pm: float | None = None
    is_service_point: bool = False
    queue_limit: int = Field(default=10, ge=0)


class Venue(BaseModel):
    venue_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    zones: list[Zone] = Field(min_length=1)
    connections: list[Connection] = Field(default_factory=list)
    # key -> label, e.g. "door2.capacity_pps": "ASSUMPTION — ...".
    # These values are configuration, never safety limits.
    assumptions: dict[str, str] = Field(default_factory=dict)

    @field_validator("assumptions")
    @classmethod
    def _labels_are_assumptions(cls, value: dict[str, str]) -> dict[str, str]:
        for key, label in value.items():
            if not label.startswith("ASSUMPTION"):
                raise ValueError(f"assumption {key!r} must start with 'ASSUMPTION', got {label!r}")
        return value

    @model_validator(mode="after")
    def _validate_graph(self) -> "Venue":
        seen: set[str] = set()
        for zone in self.zones:
            if zone.zone_id in seen:
                raise ValueError(f"duplicate zone_id {zone.zone_id!r} in zones")
            seen.add(zone.zone_id)

        conn_ids: set[str] = set()
        for conn in self.connections:
            if conn.conn_id in conn_ids:
                raise ValueError(f"duplicate conn_id {conn.conn_id!r} in connections")
            conn_ids.add(conn.conn_id)
            if conn.from_zone not in seen:
                raise ValueError(
                    f"connection {conn.conn_id!r} references unknown from_zone {conn.from_zone!r}"
                )
            if conn.to_zone not in seen:
                raise ValueError(
                    f"connection {conn.conn_id!r} references unknown to_zone {conn.to_zone!r}"
                )

        sources = {z.zone_id for z in self.zones if z.kind == "source"}
        exits = {z.zone_id for z in self.zones if z.kind == "exit"}
        if not sources:
            raise ValueError("venue needs at least one zone of kind 'source'")
        if not exits:
            raise ValueError("venue needs at least one zone of kind 'exit'")

        reachable = set(sources)
        for _ in range(len(self.zones)):
            grown = {
                conn.to_zone for conn in self.connections if conn.from_zone in reachable
            } - reachable
            if not grown:
                break
            reachable |= grown
        unreachable = seen - reachable
        if unreachable:
            raise ValueError("zone not reachable from a source: " + ", ".join(sorted(unreachable)))
        return self

    def zone(self, zone_id: str) -> Zone:
        for zone in self.zones:
            if zone.zone_id == zone_id:
                return zone
        raise KeyError(zone_id)

    def connection(self, conn_id: str) -> Connection:
        for conn in self.connections:
            if conn.conn_id == conn_id:
                return conn
        raise KeyError(conn_id)

    def boundary_connections(self) -> tuple[Connection, ...]:
        return tuple(
            conn
            for conn in self.connections
            if self.zone(conn.from_zone).kind == "source" or self.zone(conn.to_zone).kind == "exit"
        )

    def service_points(self) -> tuple[Connection, ...]:
        return tuple(c for c in self.connections if c.is_service_point)

    def configurable_keys(self) -> tuple[str, ...]:
        """Every value that is an assumption rather than a measurement."""
        keys: list[str] = []
        for zone in self.zones:
            keys.extend(
                f"{zone.zone_id}.{name}" for name in ("area_m2", "reference_density", "jam_density")
            )
        for conn in self.connections:
            keys.extend(f"{conn.conn_id}.{name}" for name in ("capacity_pps", "queue_limit"))
            if conn.per_staff_rate_pm is not None:
                keys.append(f"{conn.conn_id}.per_staff_rate_pm")
        return tuple(keys)

    def unlabelled_config(self) -> tuple[str, ...]:
        """Configurable keys with no ASSUMPTION label."""
        return tuple(key for key in self.configurable_keys() if key not in self.assumptions)
