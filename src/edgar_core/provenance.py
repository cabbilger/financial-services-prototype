"""Provenance and result types.

Every value a tool returns is wrapped in `Result[T]` with at least one `Provenance` record, or
replaced by `NotFound` with a reason and the URLs that were consulted. Tools never return a
silent default.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import TypeGuard

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from edgar_core.urls import normalize_accession, normalize_cik


class Provenance(BaseModel):
    """Where a value came from.

    `cik` and `accession` are normalized on construction (10-digit CIK, dashed accession).
    XBRL fields are set only for values taken from XBRL facts.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    url: str = Field(min_length=1)
    retrieved_at: datetime
    cik: str
    accession: str | None = None
    form: str | None = None
    filed: date | None = None
    # XBRL
    taxonomy: str | None = None
    tag: str | None = None
    unit: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    frame: str | None = None

    @field_validator("url")
    @classmethod
    def _url_is_http(cls, v: str) -> str:
        if not v.startswith(("https://", "http://")):
            raise ValueError(f"provenance url must be absolute http(s): {v!r}")
        return v

    @field_validator("retrieved_at")
    @classmethod
    def _tz_aware(cls, v: datetime) -> datetime:
        if v.tzinfo is None or v.utcoffset() is None:
            raise ValueError("retrieved_at must be timezone-aware")
        return v

    @field_validator("cik", mode="before")
    @classmethod
    def _norm_cik(cls, v: object) -> str:
        if isinstance(v, int | str):
            return normalize_cik(v)
        raise ValueError(f"cik must be int or str, got {type(v).__name__}")

    @field_validator("accession")
    @classmethod
    def _norm_accession(cls, v: str | None) -> str | None:
        return None if v is None else normalize_accession(v)

    @model_validator(mode="after")
    def _period_order(self) -> Provenance:
        if (
            self.period_start is not None
            and self.period_end is not None
            and self.period_start > self.period_end
        ):
            raise ValueError("period_start is after period_end")
        return self


class Result[T](BaseModel):
    """A value plus the provenance records it was derived from (at least one)."""

    model_config = ConfigDict(frozen=True)

    value: T
    provenance: list[Provenance] = Field(min_length=1)


class NotFound(BaseModel):
    """An explicit absence: why nothing was returned and which URLs were consulted."""

    model_config = ConfigDict(frozen=True)

    reason: str = Field(min_length=1)
    urls_consulted: list[str] = Field(default_factory=list[str])


def is_found[T](outcome: Result[T] | NotFound) -> TypeGuard[Result[T]]:
    """Type-narrowing helper: True when `outcome` is a `Result`."""
    return isinstance(outcome, Result)
