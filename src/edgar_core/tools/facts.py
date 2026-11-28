"""get_fact_series (Phase 1B step 4) and get_frame (stub).

Rules live in `edgar_core.factrules` (ADR-0009); revenue tag selection and the bank/insurer
exclusion are in ADR-0008.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from edgar_core.factrules import (
    ADDITIVE_FACTS,
    DerivedQ4,
    DurationClass,
    Occurrence,
    PeriodFacts,
    dedup,
    is_per_share_unit,
)
from edgar_core.factrules import derive_q4 as derive_q4_periods
from edgar_core.http import EdgarHTTPError
from edgar_core.models.submissions import Submissions
from edgar_core.provenance import NotFound, Provenance, Result
from edgar_core.tools.base import ToolContext
from edgar_core.urls import IdentifierError, companyconcept_url, normalize_cik, submissions_url

PeriodType = Literal["duration", "instant"]

# ADR-0008. Order matters: per period, the first candidate that reports it is used.
REVENUE_TAGS: tuple[str, ...] = (
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    "Revenues",
    "SalesRevenueNet",
)
CONTRACT_REVENUE_TAGS = frozenset(REVENUE_TAGS[:2])
NAMED_ITEMS: dict[str, tuple[str, ...]] = {"revenue": REVENUE_TAGS}

# ADR-0008: generic revenue is not meaningful for these SIC codes.
BANK_SIC = frozenset({"6020", "6021", "6022", "6029", "6035", "6036"})
INSURER_SIC = frozenset({"6311", "6321", "6324", "6331", "6351", "6361", "6399", "6411"})


def concept_unit(unit: str) -> str:
    """Company-concept unit keys use 'USD/shares'; accept the URL form 'USD-per-shares' too."""
    u = unit.strip()
    if "-per-" in u:
        num, _, den = u.partition("-per-")
        return f"{num}/{den}"
    return " ".join(u.split()).replace(" / ", "/")


class GetFactSeriesInput(BaseModel):
    cik: str
    item_or_tag: str = Field(
        description="'revenue' (candidate tags per ADR-0008), or an explicit tag such as "
        "'us-gaap:Revenues' (taxonomy defaults to us-gaap)."
    )
    unit: str = Field(description="USD, shares, USD/shares (or USD-per-shares), pure.")
    period_type: PeriodType = Field(
        description="'duration' for income/cash-flow items, 'instant' for balance-sheet items."
    )
    derive_q4: bool = Field(
        default=False,
        description="Also derive fourth-quarter values (duration, non-per-share items only).",
    )


class ComponentRef(BaseModel):
    period_start: date | None
    period_end: date
    value: Decimal
    accession: str


class FactPoint(BaseModel):
    period_start: date | None = Field(description="None for instant facts.")
    period_end: date
    duration_days: int | None = Field(description="Inclusive day count; None for instants.")
    duration_class: DurationClass
    value: Decimal = Field(description="Last-reported value (or the derived value).")
    taxonomy: str
    tag: str = Field(description="The tag this point was taken from.")
    unit: str
    accession: str | None = Field(description="Last-reported filing; None for derived points.")
    form: str | None
    filed: date | None
    frame: str | None = Field(description="SEC frame on the selected occurrence, if present.")
    frame_evidence_accession: str | None = None
    frame_evidence_frame: str | None = None
    frame_evidence_value: Decimal | None = None
    first_reported_value: Decimal | None
    first_reported_accession: str | None
    first_reported_filed: date | None
    restated: bool = Field(description="True only when first- and last-reported values differ.")
    occurrences: int = Field(description="How many times filings reported this period.")
    same_filing_conflict: bool = Field(
        description="One filing reported this period with different values."
    )
    tag_conflict: bool = Field(
        description="Revenues and a contract-with-customers tag disagree for this period."
    )
    alternatives: dict[str, Decimal] = Field(
        description="Last-reported value of every candidate tag that reports this period."
    )
    warnings: list[str]
    derived: bool = Field(description="True for computed values (derived Q4).")
    derivation: str | None = Field(description="How a derived value was computed.")
    components: list[ComponentRef] = Field(description="Inputs of a derived value.")
    reported_occurrences: list[ComponentRef] = Field(
        default_factory=list[ComponentRef],
        description="Reported values with their filing accessions.",
    )


class Q4GapOut(BaseModel):
    annual_start: date
    annual_end: date
    tag: str
    reason: str


class GetFactSeriesOutput(BaseModel):
    cik: str
    item_or_tag: str
    taxonomy: str
    tags_considered: list[str]
    tags_found: list[str] = Field(description="Candidate tags that report facts in this unit.")
    unit: str
    period_type: PeriodType
    sic: str | None = Field(description="SIC code checked for the revenue item.")
    points: list[FactPoint] = Field(description="Reported periods, sorted by end then start.")
    derived_q4: list[FactPoint] = Field(description="Derived Q4 points (if requested).")
    q4_gaps: list[Q4GapOut] = Field(description="Annual periods for which Q4 couldn't be derived.")


def _parse_item(item_or_tag: str) -> tuple[str, tuple[str, ...], bool]:
    """(taxonomy, candidate tags, is_named_item)."""
    s = item_or_tag.strip()
    if s.lower() in NAMED_ITEMS:
        return "us-gaap", NAMED_ITEMS[s.lower()], True
    taxonomy, sep, tag = s.partition(":")
    if not sep:
        taxonomy, tag = "us-gaap", s
    return taxonomy, (tag,), False


def _occurrences(
    body: object,
    taxonomy: str,
    tag: str,
    unit: str,
    period_type: PeriodType,
    url: str,
    retrieved_at: datetime,
) -> tuple[list[Occurrence], list[str]]:
    from edgar_core.models.companyfacts import Concept

    concept = Concept.model_validate(body)
    facts = concept.units.get(unit, [])
    occ = [
        Occurrence(
            taxonomy=taxonomy,
            tag=tag,
            unit=unit,
            start=f.start,
            end=f.end,
            val=f.val,
            accn=f.accn,
            fy=f.fy,
            fp=f.fp,
            form=f.form,
            filed=f.filed,
            frame=f.frame,
            source_url=url,
            retrieved_at=retrieved_at,
        )
        for f in facts
        if (f.start is None) == (period_type == "instant")
    ]
    return occ, sorted(concept.units)


def _point(p: PeriodFacts, alternatives: dict[str, Decimal], tag_conflict: bool) -> FactPoint:
    framed = p.framed
    warnings = list(p.warnings)
    if tag_conflict:
        others = ", ".join(f"{t}={v}" for t, v in alternatives.items())
        warnings.append(f"tag conflict: candidate tags disagree for this period ({others})")
    return FactPoint(
        period_start=p.start,
        period_end=p.end,
        duration_days=p.duration_days,
        duration_class=p.duration_class,
        value=p.last.val,
        taxonomy=p.taxonomy,
        tag=p.tag,
        unit=p.unit,
        accession=p.last.accn,
        form=p.last.form,
        filed=p.last.filed,
        frame=p.last.frame,
        frame_evidence_accession=framed.accn if framed else None,
        frame_evidence_frame=framed.frame if framed else None,
        frame_evidence_value=framed.val if framed else None,
        first_reported_value=p.first.val,
        first_reported_accession=p.first.accn,
        first_reported_filed=p.first.filed,
        restated=p.restated,
        occurrences=len(p.occurrences),
        same_filing_conflict=bool(p.same_filing_conflicts),
        tag_conflict=tag_conflict,
        alternatives=alternatives,
        warnings=warnings,
        derived=False,
        derivation=None,
        components=[],
        reported_occurrences=[
            ComponentRef(period_start=o.start, period_end=o.end, value=o.val, accession=o.accn)
            for o in p.occurrences
        ],
    )


def _prov(cik: str, o: Occurrence, frame: str | None) -> Provenance:
    return Provenance(
        url=o.source_url,
        retrieved_at=o.retrieved_at,
        cik=cik,
        accession=o.accn,
        form=o.form,
        filed=o.filed,
        taxonomy=o.taxonomy,
        tag=o.tag,
        unit=o.unit,
        period_start=o.start,
        period_end=o.end,
        frame=frame,
    )


def get_fact_series(
    cik: str,
    item_or_tag: str,
    unit: str,
    period_type: PeriodType,
    derive_q4: bool = False,
    *,
    ctx: ToolContext,
) -> Result[GetFactSeriesOutput] | NotFound:
    """Return a de-duplicated time series of one XBRL fact for one company.

    Periods are identified by start/end dates (fy/fp describe the filing, not the period) and
    classified by length in days. Each point carries the last-reported value, the
    first-reported value, `restated`, the tag used, and flags for same-filing and tag conflicts;
    a disagreement with the SEC frame is a warning. Units and duration/instant are never mixed.
    'revenue' tries the ADR-0008 candidate tags per period and returns NotFound for banks and
    insurers. With derive_q4, Q4 = annual - nine-month year-to-date (fallback annual - Q1-Q3),
    labelled derived; never for per-share or instant items. Segment values are not available.
    """
    padded = normalize_cik(cik)
    taxonomy, tags, named = _parse_item(item_or_tag)
    cunit = concept_unit(unit)
    consulted: list[str] = []

    if derive_q4 and period_type == "instant":
        return NotFound(reason="Q4 derivation applies to duration items only", urls_consulted=[])
    if derive_q4 and is_per_share_unit(cunit):
        return NotFound(
            reason=f"Per-share items ({cunit}) are never derived: a Q4 per-share value is not "
            "annual minus nine months (share counts differ by period)",
            urls_consulted=[],
        )

    if derive_q4 and any((taxonomy, tag, cunit) not in ADDITIVE_FACTS for tag in tags):
        return NotFound(
            reason="Q4 derivation requires an explicitly supported additive fact",
            urls_consulted=[],
        )

    sic: str | None = None
    if named:
        sub_url = submissions_url(padded)
        consulted.append(sub_url)
        try:
            sub = Submissions.model_validate_json(ctx.client.get(sub_url).body)
        except EdgarHTTPError as exc:
            if exc.status == 404:
                return NotFound(
                    reason=f"No EDGAR submissions for CIK {padded}", urls_consulted=consulted
                )
            raise
        sic = sub.sic
        if sic in BANK_SIC or sic in INSURER_SIC:
            kind = "bank" if sic in BANK_SIC else "insurer"
            return NotFound(
                reason=f"Generic revenue is not defined for banks and insurers (ADR-0008); "
                f"CIK {padded} has SIC {sic} ({sub.sic_description}, {kind})",
                urls_consulted=consulted,
            )

    per_tag: dict[str, list[PeriodFacts]] = {}
    units_seen: dict[str, list[str]] = {}
    for tag in tags:
        try:
            url = companyconcept_url(padded, taxonomy, tag)
        except IdentifierError as exc:
            return NotFound(reason=str(exc), urls_consulted=consulted)
        consulted.append(url)
        try:
            resp = ctx.client.get(url)
        except EdgarHTTPError as exc:
            if exc.status == 404:  # EDGAR answers 404 for tags the company never used
                continue
            raise
        occ, units = _occurrences(
            resp.json_body(), taxonomy, tag, cunit, period_type, resp.url, resp.retrieved_at
        )
        units_seen[tag] = units
        if occ:
            per_tag[tag] = dedup(occ)

    if not per_tag:
        seen = "; ".join(f"{t}: {', '.join(u)}" for t, u in units_seen.items()) or "none"
        return NotFound(
            reason=f"No {period_type} facts in unit {cunit} for {', '.join(tags)} "
            f"(units reported: {seen})",
            urls_consulted=consulted,
        )

    # Per period, the first candidate tag that reports it.
    by_period: dict[tuple[date | None, date], dict[str, PeriodFacts]] = {}
    for tag in tags:
        for p in per_tag.get(tag, []):
            by_period.setdefault((p.start, p.end), {})[tag] = p
    points: list[FactPoint] = []
    selected: dict[tuple[date | None, date], PeriodFacts] = {}
    for key in sorted(by_period, key=lambda k: (k[1], k[0] or k[1])):
        cands = by_period[key]
        chosen = cands[next(t for t in tags if t in cands)]
        selected[key] = chosen
        alternatives = {t: p.last.val for t, p in cands.items()}
        conflict = _tag_conflict(cands)
        points.append(_point(chosen, alternatives, conflict))

    derived: list[FactPoint] = []
    derived_prov: list[Provenance] = []
    gaps: list[Q4GapOut] = []
    if derive_q4:
        for tag, periods in per_tag.items():
            for d in derive_q4_periods(periods):
                annual = d.annual
                if selected.get((annual.start, annual.end)) is not annual:
                    continue  # this annual period is reported under a preferred tag
                assert annual.start is not None
                if isinstance(d, DerivedQ4):
                    derived.append(_derived_point(d, points))
                    derived_prov += [_prov(padded, p.last, None) for p in (annual, *d.components)]
                else:
                    gaps.append(
                        Q4GapOut(
                            annual_start=annual.start,
                            annual_end=annual.end,
                            tag=tag,
                            reason=d.reason,
                        )
                    )
        if not derived:
            detail = "; ".join(f"{g.annual_start}..{g.annual_end}: {g.reason}" for g in gaps)
            return NotFound(
                reason=f"No Q4 could be derived: {detail or 'no annual periods'}",
                urls_consulted=consulted,
            )
        derived.sort(key=lambda p: p.period_end)

    prov = [_prov(padded, selected[(p.period_start, p.period_end)].last, p.frame) for p in points]
    prov += derived_prov

    return Result[GetFactSeriesOutput](
        value=GetFactSeriesOutput(
            cik=padded,
            item_or_tag=item_or_tag,
            taxonomy=taxonomy,
            tags_considered=list(tags),
            tags_found=[t for t in tags if t in per_tag],
            unit=cunit,
            period_type=period_type,
            sic=sic,
            points=points,
            derived_q4=derived,
            q4_gaps=gaps,
        ),
        provenance=prov,
    )


def _tag_conflict(cands: dict[str, PeriodFacts]) -> bool:
    """Revenues and a contract-with-customers tag both report the period with different values."""
    if "Revenues" not in cands or not any(t in cands for t in CONTRACT_REVENUE_TAGS):
        return False
    vals = {p.last.val for t, p in cands.items() if t == "Revenues" or t in CONTRACT_REVENUE_TAGS}
    return len(vals) > 1


def _derived_point(d: DerivedQ4, points: list[FactPoint]) -> FactPoint:
    annual_point = next(
        p for p in points if (p.period_start, p.period_end) == (d.annual.start, d.annual.end)
    )
    comps = [d.annual, *d.components]
    warnings = [w for p in comps for w in p.warnings]
    if annual_point.tag_conflict:
        warnings.append("the annual value has a tag conflict; see the annual point")
    return FactPoint(
        period_start=d.start,
        period_end=d.end,
        duration_days=(d.end - d.start).days + 1,
        duration_class="quarter",
        value=d.value,
        taxonomy=d.annual.taxonomy,
        tag=d.annual.tag,
        unit=d.annual.unit,
        accession=None,
        form=None,
        filed=None,
        frame=None,
        first_reported_value=None,
        first_reported_accession=None,
        first_reported_filed=None,
        restated=any(p.restated for p in comps),
        occurrences=0,
        same_filing_conflict=any(p.same_filing_conflicts for p in comps),
        tag_conflict=annual_point.tag_conflict,
        alternatives={},
        warnings=warnings,
        derived=True,
        derivation=(
            "annual minus nine-month year-to-date (last-reported values)"
            if d.method == "annual_minus_nine_months"
            else "annual minus Q1, Q2 and Q3 (last-reported values; no nine-month value)"
        ),
        components=[
            ComponentRef(
                period_start=p.start, period_end=p.end, value=p.last.val, accession=p.last.accn
            )
            for p in comps
        ],
    )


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
