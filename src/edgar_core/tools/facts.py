"""get_fact_series and get_frame (Phase 1A: signatures only)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from edgar_core.provenance import NotFound, Result
from edgar_core.tools.base import ToolContext

PeriodType = Literal["duration", "instant"]


class GetFactSeriesInput(BaseModel):
    cik: str
    item_or_tag: str = Field(
        description="A named item (e.g. 'revenue') resolved via a documented tag candidate list, "
        "or an explicit tag such as 'us-gaap:Revenues'."
    )
    unit: str = Field(description="USD, shares, USD/shares, pure. Units are never mixed.")
    period_type: PeriodType = Field(
        description="'duration' for income/cash-flow items, 'instant' for balance-sheet items."
    )


class FactPoint(BaseModel):
    period_start: date | None
    period_end: date
    value: Decimal
    accession: str
    form: str | None
    filed: date
    frame: str | None
    first_reported_value: Decimal
    first_reported_accession: str
    derived: bool = Field(description="True for computed values such as derived Q4.")


class GetFactSeriesOutput(BaseModel):
    cik: str
    taxonomy: str
    tag: str = Field(description="The tag actually used.")
    tags_considered: list[str]
    unit: str
    period_type: PeriodType
    points: list[FactPoint]


def get_fact_series(
    cik: str, item_or_tag: str, unit: str, period_type: PeriodType, *, ctx: ToolContext
) -> Result[GetFactSeriesOutput] | NotFound:
    """Return a de-duplicated time series of one XBRL fact for one company.

    Periods are identified by start/end dates (fy/fp describe the filing, not the period).
    Repeated reports are collapsed to the latest filed value; first-reported values are kept.
    Never mixes units or duration with instant facts. Segment (dimensional) values are not
    available here. Reports which tag was used.
    """
    raise NotImplementedError("get_fact_series is implemented in Phase 1B")


class GetFrameInput(BaseModel):
    tag: str = Field(description="Tag, optionally prefixed with taxonomy: 'us-gaap:Revenues'.")
    unit: str = Field(description="Unit as used in frames URLs, e.g. 'USD', 'USD-per-shares'.")
    period: str = Field(description="CY2024 (annual), CY2024Q4 (quarter), CY2024Q4I (instant).")


class FramePoint(BaseModel):
    cik: str
    entity_name: str
    accession: str
    period_start: date | None
    period_end: date
    value: Decimal


class GetFrameOutput(BaseModel):
    taxonomy: str
    tag: str
    unit: str
    period: str
    points: list[FramePoint]


def get_frame(
    tag: str, unit: str, period: str, *, ctx: ToolContext
) -> Result[GetFrameOutput] | NotFound:
    """Return one fact across all companies for a calendar-aligned period (XBRL frames).

    Frames are calendar-aligned, so a company's fiscal year may map to a different frame.
    One value per company: the latest filed for that period.
    """
    raise NotImplementedError("get_frame is implemented in Phase 1B")
