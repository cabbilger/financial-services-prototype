"""Compliant HTTP client for SEC EDGAR.

Request flow for `EdgarClient.get(url)`:

0. Refuse any URL outside the SEC host allowlist (`check_url`). The same check runs on every
   redirect hop, so no request (and no User-Agent with its contact address) can be sent to a
   host other than www.sec.gov, data.sec.gov or efts.sec.gov. The client only issues GETs.
1. Look up the on-disk cache.
2. Offline mode: return the cached entry (any age) or raise `OfflineCacheMiss`.
3. Fresh entry: return it (`cache="hit"`). No network.
4. Otherwise validate `SEC_USER_AGENT` (raises `UserAgentError`), then for each attempt:
   wait on the process-wide rate limiter, send the request with the User-Agent,
   `Accept-Encoding: gzip, deflate`, and `If-None-Match` / `If-Modified-Since` if stale.
5. 429 / 5xx / transport errors: retry up to `max_retries` times with exponential backoff and
   jitter, or exactly `Retry-After` when the server sends it. Other 4xx: no retry.
6. 304: mark the cached entry revalidated. 200: store it. 404: store it as a negative entry
   and raise `EdgarHTTPError(status=404)`; cached 404s are replayed the same way (also
   offline), so "EDGAR has no such resource" survives replay. Anything else:
   `EdgarHTTPError`, not cached.
7. Write one JSON log line per `get` call.

A stale entry is never served when a revalidation fails; the error is raised instead.
"""

from __future__ import annotations

import json
import random
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from types import TracebackType
from typing import Any, Literal, Self
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict

from edgar_core.cache import CachedResponse, DiskCache
from edgar_core.config import Settings
from edgar_core.ratelimit import RateLimiter, global_rate_limiter

CacheStatus = Literal["hit", "miss", "revalidated"]

ACCEPT_ENCODING = "gzip, deflate"
BACKOFF_BASE_SECONDS = 1.0
BACKOFF_CAP_SECONDS = 60.0
# A Retry-After longer than this is not slept through; the request fails with the reason instead.
MAX_RETRY_AFTER_SECONDS = 300.0


# The only hosts this client will contact. Extending this list is a security decision; see
# SECURITY.md.
ALLOWED_HOSTS = frozenset({"www.sec.gov", "data.sec.gov", "efts.sec.gov"})


class DisallowedURLError(ValueError):
    """Raised for any URL the client must not contact."""


def check_url(url: str) -> str:
    """Return `url` if it is an https URL on an allowed SEC host, else raise.

    Rejects other schemes, other hosts (including look-alikes such as `sec.gov.evil.com`),
    embedded credentials and non-default ports.
    """
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as exc:
        raise DisallowedURLError(f"Malformed URL {url!r}") from exc
    host = (parts.hostname or "").lower()
    if parts.scheme != "https":
        raise DisallowedURLError(f"Only https URLs are allowed, got {url!r}")
    if host not in ALLOWED_HOSTS:
        raise DisallowedURLError(
            f"Host {host!r} is not an allowed SEC host ({', '.join(sorted(ALLOWED_HOSTS))})"
        )
    if parts.username is not None or parts.password is not None:
        raise DisallowedURLError(f"URLs with credentials are not allowed: {url!r}")
    if port not in (None, 443):
        raise DisallowedURLError(f"Non-default port not allowed: {url!r}")
    return url


def _check_outgoing(request: httpx.Request) -> None:
    """httpx request hook: runs for the initial request and every redirect hop."""
    if request.method != "GET":
        raise DisallowedURLError(f"Only GET is allowed, got {request.method}")
    check_url(str(request.url))


class EdgarHTTPError(RuntimeError):
    def __init__(
        self,
        url: str,
        status: int | None,
        attempts: int,
        message: str,
        cache: CacheStatus | None = None,
    ) -> None:
        super().__init__(f"{message} (url={url}, status={status}, attempts={attempts})")
        self.url = url
        self.status = status
        self.attempts = attempts
        self.cache: CacheStatus | None = cache


class OfflineCacheMiss(RuntimeError):
    def __init__(self, url: str) -> None:
        super().__init__(f"Offline mode: {url} is not in the cache")
        self.url = url


class HttpResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    url: str
    status: int
    body: bytes
    content_type: str | None
    retrieved_at: datetime
    cache: CacheStatus
    attempts: int

    def json_body(self) -> Any:
        """Parse the body as JSON."""
        return json.loads(self.body)


LogSink = Callable[[dict[str, Any]], None]


class JsonLineLog:
    """Append-only JSON-lines request log."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.Lock()

    def __call__(self, record: dict[str, Any]) -> None:
        line = json.dumps(record, separators=(",", ":"), sort_keys=True)
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")


def parse_retry_after(value: str | None, now: datetime) -> float | None:
    """Parse a Retry-After header (delta-seconds or HTTP-date) into seconds from `now`."""
    if value is None or not value.strip():
        return None
    v = value.strip()
    if v.isdigit():
        return float(v)
    try:
        when = parsedate_to_datetime(v)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max(0.0, (when - now).total_seconds())


def _retryable_status(status: int) -> bool:
    return status == 429 or 500 <= status <= 599


class EdgarClient:
    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.BaseTransport | None = None,
        rate_limiter: RateLimiter | None = None,
        cache: DiskCache | None = None,
        log: LogSink | None = None,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        sleep: Callable[[float], None] = time.sleep,
        jitter: Callable[[], float] = random.random,
    ) -> None:
        self.settings = settings
        self.rate_limiter = rate_limiter or global_rate_limiter(settings.rate_limit_rps)
        self.cache = cache or DiskCache(settings.cache_dir)
        self._log = log or JsonLineLog(settings.log_file)
        self._now = now
        self._sleep = sleep
        self._jitter = jitter
        self._http = httpx.Client(
            transport=transport,
            timeout=settings.timeout_seconds,
            follow_redirects=True,
            max_redirects=5,
            event_hooks={"request": [_check_outgoing]},
        )

    # -- context management -------------------------------------------------

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    # -- public API ---------------------------------------------------------

    def get(self, url: str) -> HttpResponse:
        started = time.perf_counter()
        status: int | None = None
        cache_status: CacheStatus = "miss"
        attempts = 0
        error: str | None = None
        try:
            resp = self._get(url)
            status, cache_status, attempts = resp.status, resp.cache, resp.attempts
            return resp
        except EdgarHTTPError as exc:
            status, attempts, error = exc.status, exc.attempts, str(exc)
            if exc.cache is not None:
                cache_status = exc.cache
            raise
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            record: dict[str, Any] = {
                "ts": self._now().isoformat(),
                "url": url,
                "status": status,
                "cache": cache_status,
                "attempts": attempts,
                "duration_ms": round((time.perf_counter() - started) * 1000, 3),
            }
            if error is not None:
                record["error"] = error
            self._log(record)

    # -- internals ----------------------------------------------------------

    def _from_cache(self, entry: CachedResponse, cache: CacheStatus, attempts: int) -> HttpResponse:
        if entry.meta.status == 404:
            raise EdgarHTTPError(entry.meta.url, 404, attempts, "HTTP 404 (cached)", cache=cache)
        return HttpResponse(
            url=entry.meta.url,
            status=entry.meta.status,
            body=entry.body,
            content_type=entry.meta.content_type,
            retrieved_at=entry.meta.validated_at,
            cache=cache,
            attempts=attempts,
        )

    def _backoff(self, retry_number: int) -> float:
        """Equal-jitter exponential backoff: half fixed, half random."""
        d = min(BACKOFF_CAP_SECONDS, BACKOFF_BASE_SECONDS * 2 ** (retry_number - 1))
        return d / 2 + self._jitter() * d / 2

    def _get(self, url: str) -> HttpResponse:
        check_url(url)
        entry = self.cache.get(url)
        if self.settings.offline:
            if entry is None:
                raise OfflineCacheMiss(url)
            return self._from_cache(entry, "hit", 0)
        if entry is not None and self.cache.is_fresh(
            entry, now=self._now(), freshness_seconds=self.settings.cache_freshness_seconds
        ):
            return self._from_cache(entry, "hit", 0)

        headers = {
            "User-Agent": self.settings.require_user_agent(),
            "Accept-Encoding": ACCEPT_ENCODING,
        }
        if entry is not None and entry.meta.status == 200:
            if entry.meta.etag:
                headers["If-None-Match"] = entry.meta.etag
            if entry.meta.last_modified:
                headers["If-Modified-Since"] = entry.meta.last_modified

        max_attempts = self.settings.max_retries + 1
        attempt = 0
        while True:
            attempt += 1
            self.rate_limiter.acquire()
            try:
                r = self._http.get(url, headers=headers)
            except httpx.TransportError as exc:
                if attempt >= max_attempts:
                    raise EdgarHTTPError(url, None, attempt, f"transport error: {exc}") from exc
                self._sleep(self._backoff(attempt))
                continue

            if _retryable_status(r.status_code):
                if attempt >= max_attempts:
                    raise EdgarHTTPError(url, r.status_code, attempt, "retries exhausted")
                retry_after = parse_retry_after(r.headers.get("Retry-After"), self._now())
                if retry_after is not None and retry_after > MAX_RETRY_AFTER_SECONDS:
                    raise EdgarHTTPError(
                        url,
                        r.status_code,
                        attempt,
                        f"Retry-After of {retry_after:.0f}s exceeds {MAX_RETRY_AFTER_SECONDS:.0f}s",
                    )
                self._sleep(retry_after if retry_after is not None else self._backoff(attempt))
                continue
            break

        now = self._now()
        if r.status_code == 304:
            if entry is None:
                raise EdgarHTTPError(url, 304, attempt, "304 without a cached entry")
            refreshed = self.cache.mark_validated(
                entry,
                now=now,
                etag=r.headers.get("ETag"),
                last_modified=r.headers.get("Last-Modified"),
            )
            return self._from_cache(refreshed, "revalidated", attempt)
        if r.status_code == 200:
            stored = self.cache.put(
                url,
                status=200,
                body=r.content,
                etag=r.headers.get("ETag"),
                last_modified=r.headers.get("Last-Modified"),
                content_type=r.headers.get("Content-Type"),
                now=now,
            )
            return self._from_cache(stored, "miss", attempt)
        if r.status_code == 404:
            self.cache.put(
                url,
                status=404,
                body=b"",
                etag=None,
                last_modified=None,
                content_type=None,
                now=now,
            )
            raise EdgarHTTPError(url, 404, attempt, "HTTP 404", cache="miss")
        raise EdgarHTTPError(url, r.status_code, attempt, f"HTTP {r.status_code}")


def default_client(settings: Settings | None = None) -> EdgarClient:
    """Client built from the environment, using the process-wide rate limiter."""
    return EdgarClient(settings or Settings.from_env())
