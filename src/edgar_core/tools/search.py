"""search_full_text (Phase 1A: signature only)."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from edgar_core.provenance import NotFound, Result
from edgar_core.tools.base import ToolContext


class SearchFullTextInput(BaseModel):
    query: str = Field(min_length=1, description='Search phrase; quote for exact: "going concern".')
    forms: list[str] | None = None
    start: date | None = None
    end: date | None = None
    cik: str | None = None


class SearchHit(BaseModel):
    accession: str
    cik: str
    entity_name: str | None
    form: str | None
    filing_date: date | None
    document_url: str


class SearchFullTextOutput(BaseModel):
    query: str
    hits: list[SearchHit]
    total_hits: int | None


def search_full_text(
    query: str,
    forms: list[str] | None = None,
    start: date | None = None,
    end: date | None = None,
    cik: str | None = None,
    *,
    ctx: ToolContext,
) -> Result[SearchFullTextOutput] | NotFound:
    """Search the text of EDGAR filings (EDGAR full-text search, 2001 onward).

    Filter by form types, filing-date range and CIK. Hits point to documents; read them with
    get_document_text before quoting. Returns NotFound when there are no hits.
    """
    raise NotImplementedError("search_full_text is implemented in Phase 1B")
