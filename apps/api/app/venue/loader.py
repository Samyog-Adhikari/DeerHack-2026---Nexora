import json
from pathlib import Path

from app.schemas.venue import Venue

DEFAULT_VENUE_PATH = Path(__file__).resolve().parents[4] / "venues" / "demo-venue.json"


def load_venue(path: str | Path | None = None) -> Venue:
    """Read a venue JSON file and validate it. Changing the file changes the venue."""
    target = Path(path) if path is not None else DEFAULT_VENUE_PATH
    payload = json.loads(target.read_text(encoding="utf-8"))
    return Venue.model_validate(payload)
