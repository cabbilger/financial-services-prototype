from datetime import UTC, datetime, timedelta
from pathlib import Path

from edgar_core.cache import DiskCache

T0 = datetime(2026, 1, 1, tzinfo=UTC)
URL = "https://data.sec.gov/submissions/CIK0000320193.json"


def put(cache: DiskCache, url: str = URL, body: bytes = b"{}") -> None:
    cache.put(
        url,
        status=200,
        body=body,
        etag='"abc"',
        last_modified="Wed, 01 Jan 2026 00:00:00 GMT",
        content_type="application/json",
        now=T0,
    )


def test_roundtrip(tmp_path: Path) -> None:
    cache = DiskCache(tmp_path / "c")
    assert cache.get(URL) is None
    put(cache, body=b'{"a":1}')
    e = cache.get(URL)
    assert e is not None
    assert e.body == b'{"a":1}'
    assert e.meta.etag == '"abc"'
    assert e.meta.last_modified == "Wed, 01 Jan 2026 00:00:00 GMT"
    assert e.meta.status == 200
    assert e.meta.fetched_at == e.meta.validated_at == T0


def test_keyed_by_exact_url(tmp_path: Path) -> None:
    cache = DiskCache(tmp_path)
    put(cache, body=b"one")
    put(cache, url=URL + "?x=1", body=b"two")
    a, b = cache.get(URL), cache.get(URL + "?x=1")
    assert a is not None
    assert b is not None
    assert (a.body, b.body) == (b"one", b"two")


def test_freshness(tmp_path: Path) -> None:
    cache = DiskCache(tmp_path)
    put(cache)
    e = cache.get(URL)
    assert e is not None
    assert cache.is_fresh(e, now=T0 + timedelta(seconds=59), freshness_seconds=60)
    assert not cache.is_fresh(e, now=T0 + timedelta(seconds=60), freshness_seconds=60)
    assert not cache.is_fresh(e, now=T0, freshness_seconds=0)


def test_mark_validated_updates_time_and_validators(tmp_path: Path) -> None:
    cache = DiskCache(tmp_path)
    put(cache)
    e = cache.get(URL)
    assert e is not None
    later = T0 + timedelta(hours=5)
    cache.mark_validated(e, now=later, etag='"new"')
    again = cache.get(URL)
    assert again is not None
    assert again.meta.validated_at == later
    assert again.meta.fetched_at == T0
    assert again.meta.etag == '"new"'
    assert again.meta.last_modified == "Wed, 01 Jan 2026 00:00:00 GMT"
    assert again.body == b"{}"


def test_url_mismatch_and_corrupt_meta_are_misses(tmp_path: Path) -> None:
    cache = DiskCache(tmp_path)
    put(cache)
    _, meta_path = cache._paths(URL)  # pyright: ignore[reportPrivateUsage]
    text = meta_path.read_text().replace(URL, "https://www.sec.gov/other")
    meta_path.write_text(text)
    assert cache.get(URL) is None
    meta_path.write_text("not json")
    assert cache.get(URL) is None


def test_missing_body_is_miss(tmp_path: Path) -> None:
    cache = DiskCache(tmp_path)
    put(cache)
    body_path, _ = cache._paths(URL)  # pyright: ignore[reportPrivateUsage]
    body_path.unlink()
    assert cache.get(URL) is None
