"""On-disk HTTP cache keyed by URL.

Each entry is two files named by sha256(url): `<key>.body` (raw decoded bytes) and
`<key>.json` (metadata). The metadata file is written last, atomically, so its presence marks a
complete entry. Only 200 responses and 404s are cached; a 404 is a negative entry with an
empty body, so that a resource EDGAR does not have is also replayable offline.

Times:
- `fetched_at`: when the body was downloaded.
- `validated_at`: when the SEC last confirmed this body (download or 304). Freshness is measured
  from here, and it is the `retrieved_at` reported in provenance.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError


class CacheMeta(BaseModel):
    model_config = ConfigDict(frozen=True)

    url: str
    status: int
    etag: str | None = None
    last_modified: str | None = None
    content_type: str | None = None
    fetched_at: datetime
    validated_at: datetime


class CachedResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    meta: CacheMeta
    body: bytes


def _atomic_write(path: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


class DiskCache:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    @staticmethod
    def key(url: str) -> str:
        return hashlib.sha256(url.encode("utf-8")).hexdigest()

    def _paths(self, url: str) -> tuple[Path, Path]:
        k = self.key(url)
        return self.directory / f"{k}.body", self.directory / f"{k}.json"

    def get(self, url: str) -> CachedResponse | None:
        body_path, meta_path = self._paths(url)
        try:
            meta = CacheMeta.model_validate_json(meta_path.read_bytes())
            body = body_path.read_bytes()
        except (FileNotFoundError, ValidationError):
            return None
        if meta.url != url:  # hash collision or tampering: treat as a miss
            return None
        return CachedResponse(meta=meta, body=body)

    def put(
        self,
        url: str,
        *,
        status: int,
        body: bytes,
        etag: str | None,
        last_modified: str | None,
        content_type: str | None,
        now: datetime,
    ) -> CachedResponse:
        self.directory.mkdir(parents=True, exist_ok=True)
        body_path, meta_path = self._paths(url)
        meta = CacheMeta(
            url=url,
            status=status,
            etag=etag,
            last_modified=last_modified,
            content_type=content_type,
            fetched_at=now,
            validated_at=now,
        )
        _atomic_write(body_path, body)
        _atomic_write(meta_path, meta.model_dump_json().encode("utf-8"))
        return CachedResponse(meta=meta, body=body)

    def mark_validated(
        self,
        entry: CachedResponse,
        *,
        now: datetime,
        etag: str | None = None,
        last_modified: str | None = None,
    ) -> CachedResponse:
        """Record a 304 revalidation, refreshing validators if the server sent new ones."""
        meta = entry.meta.model_copy(
            update={
                "validated_at": now,
                "etag": etag or entry.meta.etag,
                "last_modified": last_modified or entry.meta.last_modified,
            }
        )
        _, meta_path = self._paths(meta.url)
        _atomic_write(meta_path, meta.model_dump_json().encode("utf-8"))
        return CachedResponse(meta=meta, body=entry.body)

    @staticmethod
    def is_fresh(entry: CachedResponse, *, now: datetime, freshness_seconds: int) -> bool:
        return now - entry.meta.validated_at < timedelta(seconds=freshness_seconds)
