"""Short-lived anonymous participant session registry (SIMULATED on radar)."""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass


@dataclass
class ParticipantSession:
    participant_id: str
    zone_id: str
    created_at: float
    expires_at: float
    provenance: str = "SIMULATED"

    def to_dict(self) -> dict[str, object]:
        return {
            "participant_id": self.participant_id,
            "zone_id": self.zone_id,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "provenance": self.provenance,
        }


class ParticipantRegistry:
    """In-memory registry for short-lived anonymous zone-only sessions."""

    def __init__(self, ttl_s: float = 120.0) -> None:
        self.ttl_s = ttl_s
        self._sessions: dict[str, ParticipantSession] = {}

    def prune(self, now: float | None = None) -> int:
        at = time.time() if now is None else now
        expired = [pid for pid, sess in self._sessions.items() if sess.expires_at <= at]
        for pid in expired:
            del self._sessions[pid]
        return len(expired)

    def join(self, zone_id: str, *, now: float | None = None) -> ParticipantSession:
        at = time.time() if now is None else now
        self.prune(at)
        pid = f"p-{secrets.token_hex(4)}"
        session = ParticipantSession(
            participant_id=pid,
            zone_id=zone_id,
            created_at=at,
            expires_at=at + self.ttl_s,
            provenance="SIMULATED",
        )
        self._sessions[pid] = session
        return session

    def heartbeat(
        self, participant_id: str, zone_id: str, *, now: float | None = None
    ) -> ParticipantSession | None:
        at = time.time() if now is None else now
        self.prune(at)
        session = self._sessions.get(participant_id)
        if session is None:
            return None
        session.zone_id = zone_id
        session.expires_at = at + self.ttl_s
        return session

    def leave(self, participant_id: str) -> bool:
        return self._sessions.pop(participant_id, None) is not None

    def list_active(self, *, now: float | None = None) -> list[ParticipantSession]:
        self.prune(now)
        return list(self._sessions.values())
