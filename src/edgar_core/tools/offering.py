"""get_offering (Phase 1A: signature only)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from edgar_core.provenance import NotFound, Result
from edgar_core.tools.base import ToolContext


class GetOfferingInput(BaseModel):
    cik: str
    accession: str


class GetOfferingOutput(BaseModel):
    form: Literal["D", "D/A", "C", "C/A", "C-U", "C-AR"] | str
    issuer_name: str
    filing_date: date | None
    total_offering_amount: Decimal | None = Field(description="None when reported as indefinite.")
    total_amount_sold: Decimal | None
    total_remaining: Decimal | None
    federal_exemptions: list[str]
    industry_group: str | None
    primary_doc_url: str


def get_offering(
    cik: str, accession: str, *, ctx: ToolContext
) -> Result[GetOfferingOutput] | NotFound:
    """Parse a Form D (exempt offering notice) or Form C (crowdfunding) filing's primary XML.

    Returns the issuer, offering amounts and exemptions as filed. Returns NotFound if the filing
    is not a Form D or Form C.
    """
    raise NotImplementedError("get_offering is implemented in Phase 1B")
