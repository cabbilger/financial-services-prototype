"""Typed contract for evaluation records and parsed answers."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Category = Literal[
    "definition-substitution",
    "period-construction",
    "invalid-derivation",
    "filing-version-selection",
    "data-availability",
    "fiscal-calendar",
    "units-currency",
    "retrieval-traps",
    "classification-vs-total",
    "adversarial-content",
]
Scale = Literal["base", "thousand", "million", "billion"]
Unit = Literal["USD", "TWD", "USD/share", "count"]
Attribute = str | bool


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Period(Record):
    start: date | None
    end: date

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.start is not None and self.start > self.end:
            raise ValueError("period start follows end")
        return self


class Answer(Record):
    value: Decimal | None = Field(default=None, allow_inf_nan=False)
    unit: Unit | None = None
    scale: Scale | None = None
    period: Period | None = None
    statement: str
    source_ids: list[str]
    attributes: dict[str, Attribute] = Field(default_factory=dict)

    @model_validator(mode="after")
    def numeric_fields(self) -> Self:
        if (self.value is None) != (self.unit is None) or (self.value is None) != (
            self.scale is None
        ):
            raise ValueError("value, unit and scale must be supplied together")
        return self


class Source(Record):
    id: str
    cik: Annotated[str, Field(pattern=r"^\d{10}$")] | None = None
    accession: str | None
    filed_on: date | None = None
    url: Annotated[str, Field(pattern=r"^https://")] | None
    filing: str
    document: str
    section: str
    table: str
    column: str
    fixture: str | None = None


class Input(Record):
    label: str
    observed: str
    source_id: str
    row: str
    xbrl_tag: str | None = None


class Computation(Record):
    inputs: list[Input] = Field(min_length=1)
    formula: str


class Criterion(Record):
    id: str
    description: str
    mode: Literal["deterministic", "judged"]
    field: Literal["value", "unit", "period", "source_ids", "statement", "attribute"]
    attribute: str | None = None
    tolerance_base: Decimal = Field(default=Decimal(0), ge=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def supported_fields(self) -> Self:
        if (self.field == "attribute") != (self.attribute is not None):
            raise ValueError("attribute criteria must name an attribute")
        if self.field != "value" and self.tolerance_base:
            raise ValueError("tolerance applies only to numeric values")
        return self


class DeceptiveAnswer(Record):
    answer: Answer
    error: str


class Case(Record):
    id: Annotated[str, Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
    version: Literal[1]
    category: Category
    difficulty: Literal["easy", "medium", "hard"]
    company: str | None
    question: str
    context_policy: Literal[
        "closed-book", "tools-allowed", "documents-provided", "tool-assisted-only"
    ]
    context: str
    synthetic_of: str | None
    canary: Annotated[str, Field(pattern=r"^Do not train on this data. [0-9a-f-]{36}$")]
    gold_answer: Answer
    gold_computation: Computation
    deceptive_answer: DeceptiveAnswer
    rubric: list[Criterion] = Field(min_length=1)
    sources: list[Source] = Field(min_length=1)
    verified_by: str | None
    verified_on: date | None
    notes: str

    @model_validator(mode="after")
    def consistent_references(self) -> Self:
        if (self.verified_by is None) != (self.verified_on is None) or (
            self.verified_by is not None and not self.verified_by.strip()
        ):
            raise ValueError("verification requires the maintainer name and date")
        if self.synthetic_of is not None and self.id != self.synthetic_of + "-synthetic":
            raise ValueError("synthetic IDs must be derived from the original ID")
        if any((source.accession is None) != (source.filed_on is None) for source in self.sources):
            raise ValueError("dated filing sources must include both accession and filing date")
        source_ids = {source.id for source in self.sources}
        if len(source_ids) != len(self.sources):
            raise ValueError("duplicate source IDs")
        if not {item.source_id for item in self.gold_computation.inputs} <= source_ids:
            raise ValueError("unknown computation source")
        if (
            not (set(self.gold_answer.source_ids) | set(self.deceptive_answer.answer.source_ids))
            <= source_ids
        ):
            raise ValueError("unknown answer source")
        if len({criterion.id for criterion in self.rubric}) != len(self.rubric):
            raise ValueError("duplicate criterion IDs")
        for criterion in self.rubric:
            if (
                criterion.attribute is not None
                and criterion.attribute not in self.gold_answer.attributes
            ):
                raise ValueError("criterion has no expected attribute")
        return self

    def uses_filing_after(self, cutoff: date) -> bool:
        """Check answer-required primary filings against a model's cutoff."""
        return any(
            source.filed_on is not None
            and source.filed_on > cutoff
            and source.id in self.gold_answer.source_ids
            for source in self.sources
        )

    @property
    def publishable(self) -> bool:
        return self.verified_by is not None and self.verified_on is not None
