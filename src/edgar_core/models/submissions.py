"""Submissions (`/submissions/CIK##########.json`) models.

`filings.recent` is column-oriented: parallel lists, one element per filing. It is truncated
for long histories; older filings live in the files listed in `filings.files`, each of which has
the same column layout at its top level (`SubmissionsPage`).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from edgar_core.urls import normalize_cik


class FilingColumns(BaseModel):
    """Column-oriented filing list. All present columns must have the same length."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    accession_number: list[str] = Field(alias="accessionNumber")
    filing_date: list[str] = Field(alias="filingDate")
    report_date: list[str] = Field(default_factory=list[str], alias="reportDate")
    acceptance_date_time: list[str] = Field(default_factory=list[str], alias="acceptanceDateTime")
    act: list[str] = Field(default_factory=list[str])
    form: list[str]
    file_number: list[str] = Field(default_factory=list[str], alias="fileNumber")
    film_number: list[str] = Field(default_factory=list[str], alias="filmNumber")
    items: list[str] = Field(default_factory=list[str])
    size: list[int] = Field(default_factory=list[int])
    is_xbrl: list[int] = Field(default_factory=list[int], alias="isXBRL")
    is_inline_xbrl: list[int] = Field(default_factory=list[int], alias="isInlineXBRL")
    primary_document: list[str] = Field(default_factory=list[str], alias="primaryDocument")
    primary_doc_description: list[str] = Field(
        default_factory=list[str], alias="primaryDocDescription"
    )

    @model_validator(mode="after")
    def _same_length(self) -> FilingColumns:
        n = len(self.accession_number)
        required: dict[str, int] = {
            "filing_date": len(self.filing_date),
            "form": len(self.form),
        }
        optional: dict[str, int] = {
            "report_date": len(self.report_date),
            "acceptance_date_time": len(self.acceptance_date_time),
            "act": len(self.act),
            "file_number": len(self.file_number),
            "film_number": len(self.film_number),
            "items": len(self.items),
            "size": len(self.size),
            "is_xbrl": len(self.is_xbrl),
            "is_inline_xbrl": len(self.is_inline_xbrl),
            "primary_document": len(self.primary_document),
            "primary_doc_description": len(self.primary_doc_description),
        }
        # Optional columns may be absent (empty) but, when present, must line up.
        lengths = required | {k: m for k, m in optional.items() if m}
        bad = {k: m for k, m in lengths.items() if m != n}
        if bad:
            raise ValueError(f"filing columns have unequal lengths (expected {n}): {bad}")
        return self

    def __len__(self) -> int:
        return len(self.accession_number)


class SubmissionFile(BaseModel):
    """An entry of `filings.files`: an additional submissions page."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: str
    filing_count: int = Field(alias="filingCount")
    filing_from: str = Field(alias="filingFrom")
    filing_to: str = Field(alias="filingTo")


class Filings(BaseModel):
    model_config = ConfigDict(extra="allow")

    recent: FilingColumns
    files: list[SubmissionFile] = Field(default_factory=list[SubmissionFile])


class Submissions(BaseModel):
    """Company profile plus filing index."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    cik: str
    entity_type: str | None = Field(default=None, alias="entityType")
    sic: str | None = None
    sic_description: str | None = Field(default=None, alias="sicDescription")
    name: str
    tickers: list[str] = Field(default_factory=list[str])
    exchanges: list[str | None] = Field(default_factory=list[str | None])
    ein: str | None = None
    fiscal_year_end: str | None = Field(default=None, alias="fiscalYearEnd")
    state_of_incorporation: str | None = Field(default=None, alias="stateOfIncorporation")
    former_names: list[dict[str, object]] = Field(
        default_factory=list[dict[str, object]], alias="formerNames"
    )
    filings: Filings

    @field_validator("cik", mode="before")
    @classmethod
    def _norm_cik(cls, v: int | str) -> str:
        return normalize_cik(v)


class SubmissionsPage(FilingColumns):
    """An additional submissions file: the same columns as `filings.recent`, top-level."""
