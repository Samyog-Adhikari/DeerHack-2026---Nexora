from __future__ import annotations

from fastapi import WebSocket


class Hub:
    """Connected clients. Sends never raise on a dead socket: it is dropped."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()

    @property
    def count(self) -> int:
        return len(self._clients)

    def add(self, socket: WebSocket) -> None:
        self._clients.add(socket)

    def remove(self, socket: WebSocket) -> None:
        self._clients.discard(socket)

    async def broadcast(self, payload: dict) -> None:
        dead: list[WebSocket] = []
        for socket in list(self._clients):
            try:
                await socket.send_json(payload)
            except Exception:  # noqa: BLE001 - a closed socket must not stop the broadcast
                dead.append(socket)
        for socket in dead:
            self._clients.discard(socket)
