"""Process-wide rate limiter.

Requests are spaced at least `1 / rate` seconds apart, so no half-open one-second window ever
contains more than `rate` requests. Slots are reserved under a lock and the wait happens outside
it, so concurrent threads queue fairly without holding the lock while sleeping.

The clock and sleep function are injectable so tests are deterministic.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable

from edgar_core.config import DEFAULT_RATE_LIMIT_RPS, SEC_MAX_RPS


class RateLimiter:
    def __init__(
        self,
        rate_per_second: float = DEFAULT_RATE_LIMIT_RPS,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._lock = threading.Lock()
        self._clock = clock
        self._sleep = sleep
        self._next_slot: float | None = None
        self._rate = 0.0
        self.set_rate(rate_per_second)

    @property
    def rate(self) -> float:
        return self._rate

    def set_rate(self, rate_per_second: float) -> None:
        if not 0 < rate_per_second <= SEC_MAX_RPS:
            raise ValueError(f"rate must be in (0, {SEC_MAX_RPS}], got {rate_per_second}")
        with self._lock:
            self._rate = rate_per_second

    def acquire(self) -> float:
        """Block until a request may be sent. Returns the number of seconds waited."""
        with self._lock:
            now = self._clock()
            start = now if self._next_slot is None or now >= self._next_slot else self._next_slot
            self._next_slot = start + 1.0 / self._rate
        wait = start - now
        if wait > 0:
            self._sleep(wait)
        return wait


_global_lock = threading.Lock()
_global: RateLimiter | None = None


def global_rate_limiter(rate_per_second: float = DEFAULT_RATE_LIMIT_RPS) -> RateLimiter:
    """Return the limiter shared by every client in this process.

    If called again with a different rate, the stricter (lower) rate wins, so no configuration
    can raise the shared ceiling once a lower one is in force.
    """
    global _global
    with _global_lock:
        if _global is None:
            _global = RateLimiter(rate_per_second)
        elif rate_per_second < _global.rate:
            _global.set_rate(rate_per_second)
        return _global
