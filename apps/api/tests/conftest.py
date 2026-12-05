from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.engine.state import VenueState
from app.main import create_app
from app.schemas.venue import Venue
from app.venue.loader import load_venue


@pytest.fixture(scope="session")
def demo_venue() -> Venue:
    return load_venue()


@pytest.fixture
def state(demo_venue: Venue) -> VenueState:
    return VenueState.from_venue(demo_venue)


@pytest.fixture
def api(tmp_path: Path):
    """API client on a throwaway database, with hardware ingest disabled."""
    app = create_app(Settings(database_path=tmp_path / "sajak-test.db", device_token=None))
    with TestClient(app) as client:
        yield client


@pytest.fixture
def api_with_token(tmp_path: Path):
    """API client whose hardware ingest is enabled with a known token."""
    app = create_app(
        Settings(
            database_path=tmp_path / "sajak-hardware.db",
            device_token="test-device-token",
        )
    )
    with TestClient(app) as client:
        yield client
