"""Loader for maintainer-entered golden values."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from edgar_core.urls import normalize_cik

GOLDEN_PATH = Path(__file__).with_name("golden_values.yaml")


class GoldenValue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: str = Field(min_length=1)
    cik: str
    item: str = Field(min_length=1)
    tag: str = Field(pattern=r"^[a-z][a-z0-9-]*:[A-Za-z_][A-Za-z0-9_]*$")
    unit: str = Field(min_length=1)
    period_start: date | None
    period_end: date
    expected_value: Decimal
    source_accession: str = Field(pattern=r"^\d{10}-\d{2}-\d{6}$")
    source_document_url: str = Field(pattern=r"^https://www\.sec\.gov/Archives/")
    page_or_section: str = Field(min_length=1)
    verified_by: str = Field(min_length=1)
    verified_on: date

    @field_validator("cik", mode="before")
    @classmethod
    def _cik(cls, v: int | str) -> str:
        return normalize_cik(v)

    @field_validator("period_start", mode="before")
    @classmethod
    def _blank_start(cls, v: object) -> object:
        return None if v == "" else v


class GoldenFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    golden_values: list[GoldenValue] | None = None


def load_golden_values(path: Path = GOLDEN_PATH) -> list[GoldenValue]:
    raw: Any = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return GoldenFile.model_validate(raw).golden_values or []
