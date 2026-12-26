"""Counts events in a sliding window. Kept in memory, because Twiggy runs as one process for each copy."""

import threading
import time
from collections import deque

from fastapi import Request

from app.domain.errors import DomainError


class Window:
    def __init__(self, seconds: int):
        self.seconds = seconds
        self._times: dict[tuple, deque[float]] = {}
        self._next_cleanup = 0.0
        self._lock = threading.Lock()  # requests run on several threads

    def count(self, key: tuple) -> int:
        with self._lock:
            return self._count(key)

    def add(self, key: tuple) -> None:
        with self._lock:
            self._times.setdefault(key, deque()).append(time.monotonic())

    def clear(self, key: tuple) -> None:
        with self._lock:
            self._times.pop(key, None)

    def use(self, key: tuple, limit: int) -> None:
        """Count this event, or refuse it if there were too many."""
        with self._lock:
            if self._count(key) >= limit:
                raise DomainError(
                    "TOO_MANY_REQUESTS", "Too many requests. Please wait a little and try again."
                )
            self._times.setdefault(key, deque()).append(time.monotonic())

    def _count(self, key: tuple) -> int:
        now = time.monotonic()
        if now >= self._next_cleanup:
            # Forget old keys now and then, so made-up addresses and emails cannot fill the memory.
            self._next_cleanup = now + 60
            self._times = {k: t for k, t in self._times.items() if t and now - t[-1] <= self.seconds}
        times = self._times.get(key)
        while times and now - times[0] > self.seconds:
            times.popleft()
        return len(times or ())


def client_ip(request: Request) -> str:
    """The real address: uvicorn reads X-Forwarded-For, but only from our own proxy."""
    return request.client.host if request.client else ""
