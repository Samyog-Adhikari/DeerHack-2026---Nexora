"""Configuration for the SAJAK API, read from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

# apps/api/app/config.py -> apps/api -> apps -> repository root
REPO_ROOT = Path(__file__).resolve().parents[3]
API_ROOT = REPO_ROOT / "apps" / "api"

# Only loopback development origins are allowed unless the operator says otherwise.
DEFAULT_ORIGINS = (
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
)


def _origins_from_env() -> tuple[str, ...]:
    raw = os.environ.get("SAJAK_ALLOWED_ORIGINS", "").strip()
    if not raw:
        return DEFAULT_ORIGINS
    origins = tuple(part.strip() for part in raw.split(",") if part.strip())
    return origins or DEFAULT_ORIGINS


@dataclass(frozen=True)
class Settings:
    """Runtime settings. Every value has a safe, local development default.

    The device token is optional and unset by default: this demo exposes no
    hardware ingest route, so no device credential is needed or invented.
    """

    app_name: str = field(default_factory=lambda: os.environ.get("SAJAK_APP_NAME", "SAJAK API"))
    version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    allowed_origins: tuple[str, ...] = field(default_factory=_origins_from_env)
    database_path: Path = field(
        default_factory=lambda: Path(
            os.environ.get("SAJAK_DB_PATH", str(API_ROOT / "var" / "sajak.db"))
        )
    )
    device_token: str | None = field(
        default_factory=lambda: os.environ.get("SAJAK_DEVICE_TOKEN") or None
    )
    static_dir: Path = field(
        default_factory=lambda: Path(
            os.environ.get("SAJAK_STATIC_DIR", str(REPO_ROOT / "apps" / "web" / "public"))
        )
    )

    @property
    def database_initialized(self) -> bool:
        """False until a store creates the SQLite file; nothing is faked as ready."""
        return self.database_path.is_file()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


@dataclass(frozen=True)
class Thresholds:
    """Every threshold and rate the engine uses.

    None of these values are safety limits. They are configurable demonstration
    ASSUMPTIONs: venue areas, reference densities and capacities set the scale,
    and the indicator thresholds decide when a zone joins the attention set.
    """

    # I1 growth: 3 consecutive windows, each 10 s long.
    growth_windows: int = 3
    growth_window_s: float = 10.0

    # I2 density: at or above 70% of the zone reference density.
    density_ratio: float = 0.70

    # I3 imbalance: arrivals / departures above 1.2 over a 30 s window.
    imbalance_ratio: float = 1.2
    imbalance_window_s: float = 30.0

    # Attention hysteresis: leave only after this long all-clear.
    attention_clear_s: float = 20.0

    # Data older than this is unmeasured: never shown as safe.
    stale_limit_s: float = 5.0

    # Speed rule (Greenshields type): free speed and a floor.
    free_speed_mps: float = 1.3
    min_speed_mps: float = 0.25

    # Aggregation cycle for the published state.
    cycle_s: float = 1.0

    # Registration queue: when the arrival trend counts as rising.
    rising_windows: int = 3
    rising_window_s: float = 10.0

    # Plan evaluation: a projected route above this utilisation is flagged.
    plan_util_limit: float = 1.0


DEFAULT_THRESHOLDS = Thresholds()

LABELS: dict[str, str] = {
    "growth_windows": "ASSUMPTION — 3 consecutive 10 s windows",
    "growth_window_s": "ASSUMPTION — window length",
    "density_ratio": "ASSUMPTION — 70% of the zone reference density",
    "imbalance_ratio": "ASSUMPTION — arrivals / departures above 1.2",
    "imbalance_window_s": "ASSUMPTION — 30 s flow window",
    "attention_clear_s": "ASSUMPTION — 20 s all-clear before leaving the attention set",
    "stale_limit_s": "ASSUMPTION — no update for 5 s marks a zone unmeasured",
    "free_speed_mps": "ASSUMPTION — about 1.3 m/s free walking speed",
    "min_speed_mps": "ASSUMPTION — speed floor in a dense zone",
    "cycle_s": "ASSUMPTION — 1 s aggregation cycle",
    "rising_windows": "ASSUMPTION — arrival trend over 3 windows",
    "rising_window_s": "ASSUMPTION — 10 s trend window",
    "plan_util_limit": "ASSUMPTION — projected load above capacity is flagged",
}
