"""Data model for todo items."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone


@dataclass
class Todo:
    id: int
    title: str
    done: bool
    created_at: str  # ISO 8601, e.g. "2026-06-01T09:15:32+00:00"

    @staticmethod
    def now_iso() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def to_dict(self) -> dict:
        return asdict(self)
