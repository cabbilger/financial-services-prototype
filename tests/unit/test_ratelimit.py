import threading

import pytest

from edgar_core import ratelimit
from edgar_core.ratelimit import RateLimiter, global_rate_limiter
from tests.unit.conftest import FakeClock


def make(rate: float = 8.0) -> tuple[RateLimiter, FakeClock, list[float]]:
    clock = FakeClock()
    times: list[float] = []
    rl = RateLimiter(rate, clock=clock.monotonic, sleep=clock.sleep)
    return rl, clock, times


def test_spacing_at_default_rate() -> None:
    rl, clock, times = make(8.0)
    for _ in range(9):
        rl.acquire()
        times.append(clock.t)
    assert times == pytest.approx([i * 0.125 for i in range(9)])
    # No half-open one-second window holds more than 8 requests.
    for start in times:
        assert sum(1 for t in times if start <= t < start + 1.0) <= 8


def test_first_request_does_not_wait() -> None:
    rl, clock, _ = make()
    assert rl.acquire() == 0
    assert clock.sleeps == []


def test_idle_time_does_not_build_burst_credit() -> None:
    rl, clock, _ = make(8.0)
    rl.acquire()
    clock.advance(10.0)
    assert rl.acquire() == 0
    assert rl.acquire() == pytest.approx(0.125)


def test_partial_elapsed_time_is_credited() -> None:
    rl, clock, _ = make(8.0)
    rl.acquire()
    clock.advance(0.1)
    assert rl.acquire() == pytest.approx(0.025)


@pytest.mark.parametrize("rate", [0, -1, 10.01])
def test_invalid_rate(rate: float) -> None:
    with pytest.raises(ValueError, match="rate"):
        RateLimiter(rate)


def test_threads_get_distinct_slots() -> None:
    lock = threading.Lock()
    t = [0.0]
    granted: list[float] = []

    def clock() -> float:
        with lock:
            return t[0]

    def sleep(_: float) -> None:  # time is frozen; the reservation alone is checked
        return None

    rl = RateLimiter(8.0, clock=clock, sleep=sleep)

    def worker() -> None:
        waited = rl.acquire()
        with lock:
            granted.append(waited)

    threads = [threading.Thread(target=worker) for _ in range(16)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert sorted(granted) == pytest.approx([i * 0.125 for i in range(16)])


def test_global_limiter_is_shared_and_strictest_rate_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ratelimit, "_global", None)
    a = global_rate_limiter(8.0)
    b = global_rate_limiter(8.0)
    assert a is b
    global_rate_limiter(5.0)
    assert a.rate == 5.0
    global_rate_limiter(9.0)
    assert a.rate == 5.0
