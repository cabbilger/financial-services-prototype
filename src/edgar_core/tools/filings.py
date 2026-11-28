"""list_filings and get_filing (Phase 1A: signatures only)."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from edgar_core.provenance import NotFound, Result
from edgar_core.tools.base import ToolContext


class ListFilingsInput(BaseModel):
    cik: str = Field(description="CIK, any padding.")
    forms: list[str] | None = Field(default=None, description="Form types, e.g. ['10-K','10-Q'].")
    start: date | None = Field(default=None, description="Earliest filing date, inclusive.")
    end: date | None = Field(default=None, description="Latest filing date, inclusive.")


class FilingSummary(BaseModel):
    accession: str = Field(description="Dashed accession number.")
    form: str
    filing_date: date
    report_date: date | None
    primary_document: str | None
    primary_document_url: str | None
    is_xbrl: bool | None


class ListFilingsOutput(BaseModel):
    cik: str
    filings: list[FilingSummary] = Field(description="Newest first.")
    total: int


def list_filings(
    cik: str,
    forms: list[str] | None = None,
    start: date | None = None,
    end: date | None = None,
    *,
    ctx: ToolContext,
) -> Result[ListFilingsOutput] | NotFound:
    """List a registrant's filings, newest first, optionally filtered by form and date range.

    Covers the full history: the recent list in the submissions file is merged with every
    additional submissions file. Dates filter on filing date. Amendments (e.g. 10-K/A) are
    separate form types; include them explicitly if you need them.
    """
    raise NotImplementedError("list_filings is implemented in Phase 1B")


class GetFilingInput(BaseModel):
    cik: str
    accession: str = Field(description="Accession number, dashed or undashed.")


class FilingDocument(BaseModel):
    name: str
    url: str
    doc_type: str | None
    description: str | None
    size_bytes: int | None


class GetFilingOutput(BaseModel):
    cik: str
    accession: str
    form: str | None
    filing_date: date | None
    directory_url: str
    documents: list[FilingDocument]


def get_filing(cik: str, accession: str, *, ctx: ToolContext) -> Result[GetFilingOutput] | NotFound:
    """Get one filing's metadata and the list of documents in its archive directory.

    Use the returned document URLs with get_document_text. Returns NotFound if the accession
    does not belong to the CIK or the archive directory does not exist.
    """
    raise NotImplementedError("get_filing is implemented in Phase 1B")
