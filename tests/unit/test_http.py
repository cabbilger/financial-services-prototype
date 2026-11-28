"""HTTP client tests. All traffic goes through httpx.MockTransport; nothing touches the network."""

from __future__ import annotations

import gzip
import json
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from edgar_core.config import UserAgentError
from edgar_core.http import (
    EdgarClient,
    EdgarHTTPError,
    JsonLineLog,
    OfflineCacheMiss,
    parse_retry_after,
)
from tests.unit.conftest import EPOCH, TEST_UA, Handler, Harness

URL = "https://data.sec.gov/submissions/CIK0000320193.json"


def ok(body: bytes = b'{"ok":true}', **headers: str) -> httpx.Response:
    return httpx.Response(
        200, content=body, headers={"Content-Type": "application/json", **headers}
    )


def sequence(*responses: httpx.Response | Exception) -> Iterator[httpx.Response | Exception]:
    return iter(responses)


def from_sequence(seq: Iterator[httpx.Response | Exception]) -> Handler:
    def handler(_: httpx.Request) -> httpx.Response:
        item = next(seq)
        if isinstance(item, Exception):
            raise item
        return item

    return handler


# --- User-Agent and headers --------------------------------------------------


@pytest.mark.parametrize("ua", [None, "", "NoSpaceAtAll", "NoContact here"])
def test_user_agent_enforced_before_any_request(harness: Harness, ua: str | None) -> None:
    client = harness.client(lambda _: ok(), user_agent=ua)
    with pytest.raises(UserAgentError):
        client.get(URL)
    assert harness.requests == []
    assert harness.logs[-1]["error"].startswith("UserAgentError")


def test_headers_sent(harness: Harness) -> None:
    harness.client(lambda _: ok()).get(URL)
    req = harness.requests[0]
    assert req.headers["User-Agent"] == TEST_UA
    assert req.headers["Accept-Encoding"] == "gzip, deflate"
    assert "If-None-Match" not in req.headers


def test_gzip_body_is_decoded(harness: Harness) -> None:
    payload = b'{"compressed":true}'
    client = harness.client(
        lambda _: httpx.Response(
            200, content=gzip.compress(payload), headers={"Content-Encoding": "gzip"}
        )
    )
    assert client.get(URL).json_body() == {"compressed": True}


# --- Rate limiting -------------------------------------------------------------


def test_requests_are_rate_limited(harness: Harness) -> None:
    client = harness.client(lambda _: ok())
    for i in range(10):
        client.get(f"{URL}?n={i}")
    gaps = [b - a for a, b in zip(harness.request_times, harness.request_times[1:], strict=False)]
    assert all(g == pytest.approx(0.125) for g in gaps)
    assert harness.request_times[-1] == pytest.approx(9 * 0.125)


def test_retries_pass_through_rate_limiter(harness: Harness) -> None:
    client = harness.client(
        from_sequence(sequence(httpx.Response(503), ok())), rate_limit_rps=1.0, jitter=0.0
    )
    client.get(URL)
    # backoff (0.5s) is shorter than the 1 rps spacing, so the limiter governs the retry.
    assert harness.request_times == pytest.approx([0.0, 1.0])


def test_default_clients_share_global_limiter(tmp_path: Path) -> None:
    from edgar_core.config import Settings

    s = Settings(user_agent=TEST_UA, cache_dir=tmp_path, log_file=tmp_path / "l.jsonl")
    a, b = EdgarClient(s), EdgarClient(s)
    assert a.rate_limiter is b.rate_limiter
    a.close()
    b.close()


# --- Retries and backoff -------------------------------------------------------


def test_backoff_on_429(harness: Harness) -> None:
    client = harness.client(from_sequence(sequence(httpx.Response(429), ok())), jitter=0.0)
    r = client.get(URL)
    assert r.status == 200
    assert r.attempts == 2
    assert len(harness.requests) == 2


def test_exponential_backoff_with_jitter_on_503(harness: Harness) -> None:
    seq = sequence(httpx.Response(503), httpx.Response(503), httpx.Response(503), ok())
    client = harness.client(from_sequence(seq), jitter=1.0)
    r = client.get(URL)
    assert r.attempts == 4
    backoffs = [s for s in harness.clock.sleeps if s > 0.125 + 1e-9]
    assert backoffs == pytest.approx([1.0, 2.0, 4.0])  # jitter=1.0 -> full delay


def test_jitter_lower_bound(harness: Harness) -> None:
    seq = sequence(httpx.Response(500), httpx.Response(502), ok())
    harness.client(from_sequence(seq), jitter=0.0).get(URL)
    assert harness.clock.sleeps[:1] == pytest.approx([0.5])
    assert 1.0 in [pytest.approx(s) for s in harness.clock.sleeps]


def test_retries_exhausted(harness: Harness) -> None:
    client = harness.client(lambda _: httpx.Response(503), max_retries=2)
    with pytest.raises(EdgarHTTPError) as ei:
        client.get(URL)
    assert ei.value.status == 503
    assert ei.value.attempts == 3
    assert len(harness.requests) == 3
    assert harness.logs[-1]["attempts"] == 3
    assert harness.logs[-1]["status"] == 503


@pytest.mark.parametrize("status", [400, 403, 404])
def test_no_retry_on_other_4xx(harness: Harness, status: int) -> None:
    client = harness.client(lambda _: httpx.Response(status))
    with pytest.raises(EdgarHTTPError) as ei:
        client.get(URL)
    assert ei.value.status == status
    assert len(harness.requests) == 1
    assert harness.clock.sleeps == []


def test_retry_after_seconds_honored(harness: Harness) -> None:
    seq = sequence(httpx.Response(429, headers={"Retry-After": "7"}), ok())
    harness.client(from_sequence(seq), jitter=1.0).get(URL)
    assert harness.clock.sleeps[0] == 7.0
    assert harness.request_times[1] == pytest.approx(7.0)


def test_retry_after_http_date_honored(harness: Harness) -> None:
    seq = sequence(
        httpx.Response(503, headers={"Retry-After": "Thu, 01 Jan 2026 00:00:12 GMT"}), ok()
    )
    harness.client(from_sequence(seq)).get(URL)
    assert harness.clock.sleeps[0] == pytest.approx(12.0)


def test_retry_after_too_long_fails_instead_of_ignoring(harness: Harness) -> None:
    client = harness.client(lambda _: httpx.Response(429, headers={"Retry-After": "3600"}))
    with pytest.raises(EdgarHTTPError, match="Retry-After"):
        client.get(URL)
    assert len(harness.requests) == 1


def test_parse_retry_after() -> None:
    assert parse_retry_after(None, EPOCH) is None
    assert parse_retry_after("", EPOCH) is None
    assert parse_retry_after("garbage", EPOCH) is None
    assert parse_retry_after("5", EPOCH) == 5.0
    assert parse_retry_after("Wed, 31 Dec 2025 23:59:00 GMT", EPOCH) == 0.0


def test_transport_errors_retried(harness: Harness) -> None:
    seq = sequence(httpx.ConnectError("boom"), ok())
    r = harness.client(from_sequence(seq)).get(URL)
    assert r.attempts == 2


def test_transport_errors_exhausted(harness: Harness) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    with pytest.raises(EdgarHTTPError, match="transport error"):
        harness.client(handler, max_retries=1).get(URL)


# --- Cache -------------------------------------------------------------------


def test_cache_hit_avoids_network(harness: Harness) -> None:
    client = harness.client(lambda _: ok(b'{"v":1}'))
    first = client.get(URL)
    harness.clock.advance(60)
    second = client.get(URL)
    assert (first.cache, second.cache) == ("miss", "hit")
    assert second.body == b'{"v":1}'
    assert second.retrieved_at == first.retrieved_at
    assert len(harness.requests) == 1


def test_conditional_revalidation_304(harness: Harness) -> None:
    etag, lm = '"v1"', "Wed, 31 Dec 2025 00:00:00 GMT"
    seq = sequence(ok(b'{"v":1}', ETag=etag, **{"Last-Modified": lm}), httpx.Response(304))
    client = harness.client(from_sequence(seq), cache_freshness_seconds=10)
    first = client.get(URL)
    harness.clock.advance(11)
    second = client.get(URL)
    req = harness.requests[1]
    assert req.headers["If-None-Match"] == etag
    assert req.headers["If-Modified-Since"] == lm
    assert second.cache == "revalidated"
    assert second.body == b'{"v":1}'
    assert second.status == 200
    assert second.retrieved_at > first.retrieved_at
    # revalidation restarts the freshness window
    harness.clock.advance(5)
    assert client.get(URL).cache == "hit"
    assert len(harness.requests) == 2


def test_stale_entry_replaced_by_new_200(harness: Harness) -> None:
    seq = sequence(ok(b"old", ETag='"1"'), ok(b"new", ETag='"2"'))
    client = harness.client(from_sequence(seq), cache_freshness_seconds=0)
    client.get(URL)
    r = client.get(URL)
    assert (r.cache, r.body) == ("miss", b"new")
    assert client.cache.get(URL) is not None
    assert client.cache.get(URL).meta.etag == '"2"'  # type: ignore[union-attr]


def test_failed_revalidation_does_not_serve_stale(harness: Harness) -> None:
    seq = sequence(ok(b"old", ETag='"1"'), *[httpx.Response(503)] * 4)
    client = harness.client(from_sequence(seq), cache_freshness_seconds=0)
    client.get(URL)
    with pytest.raises(EdgarHTTPError):
        client.get(URL)


def test_server_errors_are_not_cached(harness: Harness) -> None:
    seq = sequence(httpx.Response(403), ok())
    client = harness.client(from_sequence(seq))
    with pytest.raises(EdgarHTTPError):
        client.get(URL)
    assert client.get(URL).status == 200


def test_404_is_cached_as_negative_entry(harness: Harness) -> None:
    client = harness.client(from_sequence(sequence(httpx.Response(404), ok())))
    with pytest.raises(EdgarHTTPError) as first:
        client.get(URL)
    assert (first.value.status, first.value.cache) == (404, "miss")
    harness.clock.advance(60)
    with pytest.raises(EdgarHTTPError) as second:  # fresh negative entry: no request
        client.get(URL)
    assert (second.value.status, second.value.cache, second.value.attempts) == (404, "hit", 0)
    assert len(harness.requests) == 1
    assert [r["cache"] for r in harness.logs] == ["miss", "hit"]
    assert [r["status"] for r in harness.logs] == [404, 404]


def test_stale_404_is_refetched_without_validators(harness: Harness) -> None:
    client = harness.client(
        from_sequence(sequence(httpx.Response(404), ok(b"now exists"))), cache_freshness_seconds=10
    )
    with pytest.raises(EdgarHTTPError):
        client.get(URL)
    harness.clock.advance(11)
    r = client.get(URL)
    assert (r.status, r.body, r.cache) == (200, b"now exists", "miss")
    assert "If-None-Match" not in harness.requests[1].headers


def test_offline_replays_cached_404(harness: Harness) -> None:
    with pytest.raises(EdgarHTTPError):
        harness.client(lambda _: httpx.Response(404)).get(URL)
    offline = harness.client(lambda _: ok(), offline=True, user_agent=None)
    with pytest.raises(EdgarHTTPError) as e:
        offline.get(URL)
    assert (e.value.status, e.value.cache) == (404, "hit")
    assert len(harness.requests) == 1


# --- Offline mode --------------------------------------------------------------


def test_offline_miss_is_explicit_error(harness: Harness) -> None:
    client = harness.client(lambda _: ok(), offline=True)
    with pytest.raises(OfflineCacheMiss, match="not in the cache"):
        client.get(URL)
    assert harness.requests == []


def test_offline_serves_stale_cache_without_user_agent(harness: Harness) -> None:
    harness.client(lambda _: ok(b"cached")).get(URL)
    harness.clock.advance(10**7)
    offline = harness.client(lambda _: ok(b"nope"), offline=True, user_agent=None)
    r = offline.get(URL)
    assert (r.cache, r.body, r.attempts) == ("hit", b"cached", 0)
    assert len(harness.requests) == 1


# --- Logging -------------------------------------------------------------------


def test_one_json_log_line_per_request(harness: Harness) -> None:
    client = harness.client(lambda _: ok())
    client.get(URL)
    client.get(URL)
    assert [r["cache"] for r in harness.logs] == ["miss", "hit"]
    rec = harness.logs[0]
    assert set(rec) == {"ts", "url", "status", "cache", "attempts", "duration_ms"}
    assert rec["url"] == URL
    assert rec["status"] == 200
    assert rec["attempts"] == 1
    assert isinstance(rec["duration_ms"], float)
    assert rec["ts"] == EPOCH.isoformat()


def test_json_line_log_writes_file(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "log.jsonl"
    log = JsonLineLog(path)
    log({"url": "a", "status": 200})
    log({"url": "b", "status": None})
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["url"] for line in lines] == ["a", "b"]
