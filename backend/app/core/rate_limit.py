"""In-memory sliding-window rate limiter (standard library only).

Counts live in the API process, which fits the single API process in docker-compose.yml.
Several API processes would each keep their own counts; they would need a shared store such
as Redis (see docs/ROADMAP.md, decision D33).
"""

import math
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Limit:
    max_events: int
    window_seconds: float


class RateLimiter:
    """Records events per key and reports how long a key must wait before its next event."""

    def __init__(self, clock: Callable[[], float] = time.monotonic, max_keys: int = 10_000):
        self._clock = clock
        self._max_keys = max_keys
        self._events: dict[str, tuple[float, deque[float]]] = {}
        self._lock = threading.Lock()  # sync endpoints run in a thread pool

    def retry_after(self, key: str, limit: Limit) -> int:
        """Seconds until `key` may act again; 0 means it may act now. Records nothing."""
        with self._lock:
            events = self._recent(key, limit)
            if len(events) < limit.max_events:
                return 0
            return max(1, math.ceil(events[0] + limit.window_seconds - self._clock()))

    def hit(self, key: str, limit: Limit) -> None:
        with self._lock:
            if len(self._events) >= self._max_keys:
                self._sweep()
            events = self._recent(key, limit)
            events.append(self._clock())
            self._events[key] = (limit.window_seconds, events)

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)

    def _recent(self, key: str, limit: Limit) -> deque[float]:
        _, events = self._events.get(key, (limit.window_seconds, deque()))
        cutoff = self._clock() - limit.window_seconds
        while events and events[0] <= cutoff:
            events.popleft()
        return events

    def _sweep(self) -> None:
        """Forget keys whose events have all expired, so memory stays bounded."""
        now = self._clock()
        stale = [
            key
            for key, (window, events) in self._events.items()
            if not events or events[-1] <= now - window
        ]
        for key in stale:
            del self._events[key]
