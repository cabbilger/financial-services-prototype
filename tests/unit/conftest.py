"""Shared test helpers: deterministic clock, mock-transport client factory."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest

from edgar_core.cache import DiskCache
from edgar_core.config import Settings
from edgar_core.http import EdgarClient
from edgar_core.ratelimit import RateLimiter

TEST_UA = "TestApp test@example.com"
EPOCH = datetime(2026, 1, 1, tzinfo=UTC)


class FakeClock:
    """Monotonic clock + wall clock that only move when `sleep` or `advance` is called."""

    def __init__(self) -> None:
        self.t = 0.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.t

    def now(self) -> datetime:
        return EPOCH + timedelta(seconds=self.t)

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.t += seconds

    def advance(self, seconds: float) -> None:
        self.t += seconds


Handler = Callable[[httpx.Request], httpx.Response]


class Harness:
    def __init__(self, tmp_path: Path) -> None:
        self.tmp_path = tmp_path
        self.clock = FakeClock()
        self.logs: list[dict[str, Any]] = []
        self.requests: list[httpx.Request] = []
        self.request_times: list[float] = []

    def settings(self, **overrides: Any) -> Settings:
        base: dict[str, Any] = {
            "user_agent": TEST_UA,
            "cache_dir": self.tmp_path / "cache",
            "log_file": self.tmp_path / "requests.jsonl",
            "cache_freshness_seconds": 3600,
            "max_retries": 3,
        }
        base.update(overrides)
        return Settings.model_validate(base)

    def client(
        self,
        handler: Handler,
        *,
        jitter: float = 0.0,
        settings: Settings | None = None,
        **overrides: Any,
    ) -> EdgarClient:
        def recording(request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            self.request_times.append(self.clock.t)
            return handler(request)

        s = settings or self.settings(**overrides)
        return EdgarClient(
            s,
            transport=httpx.MockTransport(recording),
            rate_limiter=RateLimiter(
                s.rate_limit_rps, clock=self.clock.monotonic, sleep=self.clock.sleep
            ),
            cache=DiskCache(s.cache_dir),
            log=self.logs.append,
            now=self.clock.now,
            sleep=self.clock.sleep,
            jitter=lambda: jitter,
        )


@pytest.fixture
def harness(tmp_path: Path) -> Harness:
    return Harness(tmp_path)


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def recorded_handler() -> Handler:
    """Serve every recorded fixture at the URL it was recorded from (per its .meta.json), with
    its recorded status (200, or 404 for recorded absences); 404 for anything unrecorded.
    Lets the real client stack run end to end against real EDGAR responses."""
    import json

    by_url: dict[str, tuple[Path, int]] = {}
    for meta in FIXTURES.glob("*.meta.json"):
        m = json.loads(meta.read_text(encoding="utf-8"))
        by_url[m["url"]] = (meta.with_name(meta.name.removesuffix(".meta.json")), m["status"])

    def handler(request: httpx.Request) -> httpx.Response:
        found = by_url.get(str(request.url))
        if found is None:
            return httpx.Response(404)
        path, status = found  # recorded 404s are served as 404
        return httpx.Response(
            status, content=path.read_bytes(), headers={"Content-Type": "application/json"}
        )

    return handler


@pytest.fixture(autouse=True)
def _hermetic_env(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    """Unit tests must not depend on the caller's environment (CI sets EDGAR_OFFLINE=1; a
    developer may have SEC_USER_AGENT set). Tests that need a setting pass it explicitly."""
    import os

    for name in list(os.environ):
        if name == "SEC_USER_AGENT" or name.startswith("EDGAR_"):
            monkeypatch.delenv(name)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    """Unit tests must never reach the network: any real transport use fails loudly."""

    def blocked(self: httpx.HTTPTransport, request: httpx.Request) -> httpx.Response:
        raise RuntimeError(f"unit tests may not make network calls: {request.url}")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", blocked)
