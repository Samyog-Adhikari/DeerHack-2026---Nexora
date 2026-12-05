"""Persistence for the demo session (stdlib sqlite3 only)."""

from app.store.sqlite import SqliteStore

__all__ = ["SqliteStore"]
