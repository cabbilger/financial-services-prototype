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
    base_form: str | None = Field(description="Form without '/A', as in list_filings.")
    is_amendment: bool = Field(
        description="True for '/A' forms. EDGAR's form filter also matches amendments."
    )
    filing_date: date | None
    document_url: str


class SearchFullTextOutput(BaseModel):
    """Decisions recorded in docs/phase1b-decisions.md (step 7): report total hits versus hits
    returned, and flag truncation at EDGAR's 10,000-hit cap."""

    query: str
    hits: list[SearchHit]
    total_hits: int = Field(description="Total hits EDGAR reports (at most 10,000).")
    total_is_lower_bound: bool = Field(
        description="True when EDGAR reports relation 'gte': the true total may be larger."
    )
    returned: int = Field(description="Number of hits in this result.")
    truncated: bool = Field(
        description="True when returned < total_hits, or the total is capped at 10,000."
    )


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
