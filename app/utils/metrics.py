"""In-memory metrics counters for basic zAPI observability."""

from __future__ import annotations

import threading
from typing import Dict


class Metrics:
    """Thread-safe in-memory counters for zAPI."""

    def __init__(self) -> None:
        self._counters: Dict[str, int] = {
            "events_ingested_total": 0,
            "events_acknowledged_total": 0,
        }
        self._lock = threading.Lock()

    def increment(self, name: str, value: int = 1) -> None:
        """Increment a counter by the given value."""
        with self._lock:
            if name not in self._counters:
                self._counters[name] = 0
            self._counters[name] += value

    def get(self, name: str) -> int:
        """Return the current value of a counter."""
        with self._lock:
            return self._counters.get(name, 0)

    def get_all(self) -> Dict[str, int]:
        """Return a copy of all counters."""
        with self._lock:
            return dict(self._counters)


metrics = Metrics()


