"""companyfacts (`/api/xbrl/companyfacts/CIK##########.json`) models.

Shape: `facts[taxonomy][tag] = {label, description, units: {unit: [Fact, ...]}}`.

Note (SPEC data rule 1): `fy`, `fp` and `form` describe the *filing* that reported the fact,
not the fact's period. Period identity is `start` / `end` (and `frame` when assigned).
Instant facts have no `start`. Values are parsed as Decimal to avoid float rounding.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from edgar_core.urls import normalize_cik


class Fact(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)

    start: date | None = None
    end: date
    val: Decimal
    accn: str
    fy: int | None = None
    fp: str | None = None
    form: str | None = None
    filed: date
    frame: str | None = None

    @property
    def is_instant(self) -> bool:
        return self.start is None


class Concept(BaseModel):
    model_config = ConfigDict(extra="allow")

    label: str | None = None
    description: str | None = None
    units: dict[str, list[Fact]]


class CompanyFacts(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    cik: int
    entity_name: str = Field(alias="entityName")
    facts: dict[str, dict[str, Concept]]

    @property
    def cik_padded(self) -> str:
        return normalize_cik(self.cik)

    def concept(self, taxonomy: str, tag: str) -> Concept | None:
        return self.facts.get(taxonomy, {}).get(tag)
