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
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel

from edgar_core.config import Settings
from edgar_core.http import EdgarClient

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
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not (host == "sec.gov" or host.endswith(".sec.gov")):
        raise FixtureError(f"Fixtures may only be recorded from https://*.sec.gov, got {url!r}")


def record_fixture(
    url: str,
    name: str,
    *,
    settings: Settings,
    directory: Path,
    overwrite: bool = False,
    client: EdgarClient | None = None,
) -> Path:
    """Fetch `url` live (bypassing any existing cache) and save it as a fixture."""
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
        finally:
            if owned:
                c.close()

    target.write_bytes(resp.body)
    meta = FixtureMeta(
        url=resp.url,
        retrieved_at=resp.retrieved_at.isoformat(),
        status=resp.status,
        content_type=resp.content_type,
        sha256=hashlib.sha256(resp.body).hexdigest(),
        size=len(resp.body),
    )
    meta_path(target).write_text(
        json.dumps(meta.model_dump(), indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return target


def load_fixture_meta(path: Path) -> FixtureMeta:
    return FixtureMeta.model_validate_json(meta_path(path).read_bytes())
