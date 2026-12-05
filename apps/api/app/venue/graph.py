from app.schemas.venue import Venue


def build_graph(venue: Venue) -> dict[str, list[str]]:
    """Adjacency from each zone to the zones reachable through one connection."""
    graph: dict[str, list[str]] = {zone.zone_id: [] for zone in venue.zones}
    for conn in venue.connections:
        graph.setdefault(conn.from_zone, []).append(conn.to_zone)
    return graph


def routes_from(venue: Venue, zone_id: str) -> list[list[str]]:
    """Every source-to-exit route that passes through `zone_id`."""
    graph = build_graph(venue)
    starts = [zone.zone_id for zone in venue.zones if zone.kind == "source"]
    exits = {zone.zone_id for zone in venue.zones if zone.kind == "exit"}
    found: list[list[str]] = []

    def walk(path: list[str]) -> None:
        current = path[-1]
        if current in exits:
            if zone_id in path:
                found.append(list(path))
            return
        for neighbour in graph.get(current, []):
            if neighbour in path:
                continue
            walk([*path, neighbour])

    for start in starts:
        walk([start])
    return found
