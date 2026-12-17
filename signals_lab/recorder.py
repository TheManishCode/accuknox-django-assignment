"""In-process record of what the receivers observed.

This is a plain list on purpose. A database table would be the obvious place to
log a receiver's observations, but one of the proofs in this project rolls the
surrounding transaction back, and anything a receiver writes to the database
inside that transaction disappears with it. Keeping the observations in memory
lets the tests compare what the receiver saw *during* the save with what the
database holds *after* the rollback.
"""

from __future__ import annotations

import threading
import time
from typing import Any


class SignalRecorder:
    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    def clear(self) -> None:
        with self._lock:
            self._events.clear()

    def record(self, **fields: Any) -> None:
        fields.setdefault("thread_id", threading.get_ident())
        fields.setdefault("at", time.perf_counter())
        with self._lock:
            self._events.append(fields)

    @property
    def events(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._events)

    def kinds(self) -> list[str]:
        return [event["kind"] for event in self.events]

    def of_kind(self, kind: str) -> list[dict[str, Any]]:
        return [event for event in self.events if event["kind"] == kind]


recorder = SignalRecorder()
