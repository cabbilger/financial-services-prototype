"""Record live EDGAR responses as test fixtures (manual use only).

Each fixture is saved byte-for-byte as `<dir>/<name>` with a sidecar `<name>.meta.json` giving
the source URL, retrieval time, status, validators and sha256, so tests built on it carry
provenance too.
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from edgar_core.config import Settings
from edgar_core.http import DisallowedURLError, EdgarClient, EdgarHTTPError, check_url

_SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


class FixtureError(ValueError):
    pass


class FixtureMeta(BaseModel):
    url: str
    retrieved_at: str
    status: int
    content_type: str | None
    sha256: str
    size: int


def meta_path(path: Path) -> Path:
    return path.with_name(path.name + ".meta.json")


def _check_url(url: str) -> None:
    try:
        check_url(url)
    except DisallowedURLError as exc:
        raise FixtureError(
            f"Fixtures may only be recorded from SEC hosts (sec.gov): {exc}"
        ) from exc


def record_fixture(
    url: str,
    name: str,
    *,
    settings: Settings,
    directory: Path,
    overwrite: bool = False,
    client: EdgarClient | None = None,
    allow_not_found: bool = False,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Path:
    """Fetch `url` live (bypassing any existing cache) and save it as a fixture.

    With `allow_not_found`, a 404 is recorded too, as an empty body with `status: 404` in the
    sidecar: evidence that EDGAR answered "not found" for that URL at that time (for example a
    company-concept tag the company never used).
    """
    _check_url(url)
    if not _SAFE_NAME.fullmatch(name) or name.endswith(".meta.json"):
        raise FixtureError(f"Fixture name must be a plain file name, got {name!r}")
    if settings.offline:
        raise FixtureError("record-fixture fetches live; unset EDGAR_OFFLINE to use it")
    if not directory.is_dir():
        raise FixtureError(f"Fixture directory {directory} does not exist (run from repo root)")
    target = directory / name
    if target.exists() and not overwrite:
        raise FixtureError(f"{target} already exists; pass --force to overwrite")

    with tempfile.TemporaryDirectory(prefix="edgar-fixture-") as tmp:
        live = settings.model_copy(update={"cache_dir": Path(tmp)})
        owned = client is None
        c = client or EdgarClient(live)
        try:
            resp = c.get(url)
            body, status, content_type = resp.body, resp.status, resp.content_type
            retrieved_at, final_url = resp.retrieved_at, resp.url
        except EdgarHTTPError as exc:
            if not (allow_not_found and exc.status == 404):
                raise
            body, status, content_type = b"", 404, None
            retrieved_at, final_url = now(), url
        finally:
            if owned:
                c.close()

    target.write_bytes(body)
    meta = FixtureMeta(
        url=final_url,
        retrieved_at=retrieved_at.isoformat(),
        status=status,
        content_type=content_type,
        sha256=hashlib.sha256(body).hexdigest(),
        size=len(body),
    )
    meta_path(target).write_text(
        json.dumps(meta.model_dump(), indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return target


def load_fixture_meta(path: Path) -> FixtureMeta:
    return FixtureMeta.model_validate_json(meta_path(path).read_bytes())
