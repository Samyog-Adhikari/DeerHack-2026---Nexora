"""Small repository layer over stdlib sqlite3.

No ORM, no SQL string interpolation: every value is a bound parameter.
A connection is opened per operation, so the same store can be used from the
event loop and from request handlers without thread-sharing a cursor.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from collections.abc import Iterable, Sequence
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    mode TEXT NOT NULL,
    scenario TEXT,
    seed INTEGER,
    started_at REAL NOT NULL,
    ended_at REAL
);

CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT,
    received_at REAL NOT NULL,
    device_id TEXT NOT NULL,
    sequence_id INTEGER NOT NULL,
    door_id TEXT NOT NULL,
    count_in INTEGER NOT NULL,
    count_out INTEGER NOT NULL,
    interval_ms INTEGER NOT NULL,
    sensor_ok INTEGER NOT NULL,
    uptime_s INTEGER NOT NULL,
    provenance TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS device_sequences (
    device_id TEXT NOT NULL,
    sequence_id INTEGER NOT NULL,
    received_at REAL NOT NULL,
    PRIMARY KEY (device_id, sequence_id)
);

CREATE TABLE IF NOT EXISTS zone_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT,
    t REAL NOT NULL,
    zone_id TEXT NOT NULL,
    occupancy INTEGER NOT NULL,
    density REAL NOT NULL,
    in_attention INTEGER NOT NULL,
    in_unmeasured INTEGER NOT NULL,
    provenance TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    t REAL NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    venue_id TEXT,
    event_id TEXT,
    details TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_audit_t ON audit_log (t);
CREATE INDEX IF NOT EXISTS idx_snapshots_event_t ON zone_snapshots (event_id, t);
CREATE INDEX IF NOT EXISTS idx_readings_event ON readings (event_id, received_at);
"""

DEMO_EVENT_ID = "demo-event"


class SqliteStore:
    """Thin, explicit data access used by the runtime and the routers."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.init_schema()

    # ------------------------------------------------------------- plumbing

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        return connection

    def init_schema(self) -> None:
        with self._lock, self._connect() as connection:
            connection.executescript(SCHEMA)

    def seed_demo_event(self, scenario: str = "S1") -> str:
        """Insert the demo event once; restarts never duplicate it."""
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT INTO events (id, name, mode, scenario, seed, started_at)"
                " VALUES (?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(id) DO NOTHING",
                (DEMO_EVENT_ID, "Demo session", "simulated", scenario, 0, time.time()),
            )
        return DEMO_EVENT_ID

    # --------------------------------------------------------------- writes

    def record_reading(
        self,
        *,
        event_id: str | None,
        received_at: float,
        device_id: str,
        sequence_id: int,
        door_id: str,
        count_in: int,
        count_out: int,
        interval_ms: int,
        sensor_ok: bool,
        uptime_s: int,
        provenance: str = "MEASURED",
    ) -> tuple[int | None, bool]:
        """Store one packet. Returns (row id, duplicate)."""

        with self._lock, self._connect() as connection:
            try:
                connection.execute(
                    "INSERT INTO device_sequences (device_id, sequence_id, received_at)"
                    " VALUES (?, ?, ?)",
                    (device_id, sequence_id, received_at),
                )
            except sqlite3.IntegrityError:
                return None, True
            cursor = connection.execute(
                "INSERT INTO readings (event_id, received_at, device_id, sequence_id, door_id,"
                " count_in, count_out, interval_ms, sensor_ok, uptime_s, provenance)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    event_id,
                    received_at,
                    device_id,
                    sequence_id,
                    door_id,
                    count_in,
                    count_out,
                    interval_ms,
                    int(sensor_ok),
                    uptime_s,
                    provenance,
                ),
            )
            return int(cursor.lastrowid or 0), False

    def insert_snapshot(self, *, event_id: str, t: float, zones: Iterable[dict]) -> int:
        rows: list[tuple] = [
            (
                event_id,
                t,
                zone["zone_id"],
                zone["occupancy"],
                zone["density"],
                int(zone["in_attention"]),
                int(zone["in_unmeasured"]),
                zone["provenance"],
            )
            for zone in zones
        ]
        if not rows:
            return 0
        with self._lock, self._connect() as connection:
            connection.executemany(
                "INSERT INTO zone_snapshots (event_id, t, zone_id, occupancy, density,"
                " in_attention, in_unmeasured, provenance)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                rows,
            )
        return len(rows)

    def audit(
        self,
        *,
        t: float,
        actor: str,
        action: str,
        venue_id: str | None = None,
        event_id: str | None = None,
        details: dict | None = None,
    ) -> int:
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO audit_log (t, actor, action, venue_id, event_id, details)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (t, actor, action, venue_id, event_id, json.dumps(details or {}, default=str)),
            )
            return int(cursor.lastrowid or 0)

    # ---------------------------------------------------------------- reads

    def list_audit(self, limit: int = 50) -> list[dict]:
        bounded = max(1, min(int(limit), 500))
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT id, t, actor, action, venue_id, event_id, details"
                " FROM audit_log ORDER BY id DESC LIMIT ?",
                (bounded,),
            ).fetchall()
        return [
            {
                "id": row["id"],
                "t": row["t"],
                "actor": row["actor"],
                "action": row["action"],
                "venue_id": row["venue_id"],
                "event_id": row["event_id"],
                "details": json.loads(row["details"] or "{}"),
            }
            for row in rows
        ]

    def latest_readings(self, limit: int = 10) -> list[dict]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT received_at, device_id, sequence_id, door_id, count_in, count_out,"
                " provenance FROM readings ORDER BY id DESC LIMIT ?",
                (max(1, min(int(limit), 200)),),
            ).fetchall()
        return [dict(row) for row in rows]

    def last_reading_at(self) -> float | None:
        with self._lock, self._connect() as connection:
            row = connection.execute("SELECT MAX(received_at) AS at FROM readings").fetchone()
        return row["at"] if row else None

    TABLES: tuple[str, ...] = (
        "events",
        "readings",
        "device_sequences",
        "zone_snapshots",
        "audit_log",
    )

    def counts(self) -> dict[str, int]:
        result: dict[str, int] = {}
        with self._lock, self._connect() as connection:
            for table in self.TABLES:
                row = connection.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()
                result[table] = int(row["n"])
        return result

    def events(self) -> list[dict]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT id, name, mode, scenario, seed, started_at, ended_at FROM events"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_event(self, event_id: str) -> dict | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT id, name, mode, scenario, seed, started_at, ended_at"
                " FROM events WHERE id = ?",
                (event_id,),
            ).fetchone()
        return dict(row) if row else None

    def latest_event(self) -> dict | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT id, name, mode, scenario, seed, started_at, ended_at"
                " FROM events ORDER BY started_at DESC, rowid DESC LIMIT 1"
            ).fetchone()
        return dict(row) if row else None

    def list_readings_for_event(self, event_id: str) -> list[dict]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT id, event_id, received_at, device_id, sequence_id, door_id,"
                " count_in, count_out, interval_ms, sensor_ok, uptime_s, provenance"
                " FROM readings WHERE event_id = ? ORDER BY received_at ASC, id ASC",
                (event_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_snapshots_for_event(self, event_id: str) -> list[dict]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT id, event_id, t, zone_id, occupancy, density,"
                " in_attention, in_unmeasured, provenance"
                " FROM zone_snapshots WHERE event_id = ? ORDER BY t ASC, id ASC",
                (event_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def snapshot_times(self, event_id: str = DEMO_EVENT_ID) -> list[float]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT DISTINCT t FROM zone_snapshots WHERE event_id = ? ORDER BY t",
                (event_id,),
            ).fetchall()
        return [float(row["t"]) for row in rows]

    def audit_actions(self) -> Sequence[str]:
        return [row["action"] for row in self.list_audit(limit=500)]
