from app.schemas.venue import Connection, Venue, Zone, ZoneLayout


def make_venue(exit_capacity_pps: float = 1.5, registration_capacity_pps: float = 0.4) -> Venue:
    zones = [
        Zone(
            zone_id="OUT",
            name="Outside",
            kind="source",
            area_m2=60,
            reference_density=2.0,
            jam_density=5.0,
            layout=ZoneLayout(x=0, y=0, w=8, h=10),
        ),
        Zone(
            zone_id="HALL",
            name="Main Hall",
            kind="hall",
            area_m2=100,
            reference_density=1.0,
            jam_density=4.0,
            layout=ZoneLayout(x=10, y=0, w=12, h=10),
        ),
        Zone(
            zone_id="REG",
            name="Registration",
            kind="waiting",
            area_m2=20,
            reference_density=1.0,
            jam_density=4.0,
            layout=ZoneLayout(x=24, y=0, w=6, h=4),
            is_service_point=True,
        ),
        Zone(
            zone_id="EXIT_A",
            name="Exit A",
            kind="exit",
            area_m2=16,
            reference_density=2.0,
            jam_density=5.0,
            layout=ZoneLayout(x=24, y=6, w=6, h=4),
        ),
        Zone(
            zone_id="EXIT_B",
            name="Exit B",
            kind="exit",
            area_m2=16,
            reference_density=2.0,
            jam_density=5.0,
            layout=ZoneLayout(x=32, y=6, w=6, h=4),
        ),
    ]
    connections = [
        Connection(
            conn_id="door1",
            name="Door 1",
            from_zone="OUT",
            to_zone="HALL",
            capacity_pps=2.0,
            length_m=3,
        ),
        Connection(
            conn_id="registration",
            name="Registration desk",
            from_zone="HALL",
            to_zone="REG",
            capacity_pps=registration_capacity_pps,
            length_m=2,
            per_staff_rate_pm=4,
            is_service_point=True,
            queue_limit=8,
        ),
        Connection(
            conn_id="reg_return",
            name="Registration to Hall",
            from_zone="REG",
            to_zone="HALL",
            capacity_pps=0.6,
            length_m=2,
        ),
        Connection(
            conn_id="exit_a",
            name="Exit A",
            from_zone="HALL",
            to_zone="EXIT_A",
            capacity_pps=exit_capacity_pps,
            length_m=5,
        ),
        Connection(
            conn_id="exit_b",
            name="Exit B",
            from_zone="HALL",
            to_zone="EXIT_B",
            capacity_pps=exit_capacity_pps,
            length_m=5,
        ),
    ]
    return Venue(
        venue_id="test-venue",
        name="Test venue",
        zones=zones,
        connections=connections,
    )
