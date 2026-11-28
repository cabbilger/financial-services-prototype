"""list_filings and get_filing."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime

from pydantic import BaseModel, Field

from edgar_core.http import EdgarHTTPError, HttpResponse
from edgar_core.models.submissions import FilingColumns, Submissions, SubmissionsPage
from edgar_core.provenance import NotFound, Provenance, Result
from edgar_core.tools.base import ToolContext
from edgar_core.urls import (
    filing_directory_url,
    normalize_accession,
    normalize_cik,
    submissions_file_url,
    submissions_url,
)

AMENDMENT_SUFFIX = "/A"


def base_form(form: str) -> str:
    """The form with any amendment suffix removed (`10-K/A` -> `10-K`)."""
    return form[: -len(AMENDMENT_SUFFIX)] if is_amendment(form) else form


def is_amendment(form: str) -> bool:
    """True for amendment form types, which EDGAR marks with a `/A` suffix (`10-K/A`)."""
    return form.endswith(AMENDMENT_SUFFIX)


def normalize_form(form: str) -> str:
    return " ".join(form.split()).upper()


# --- filing history (shared by list_filings and get_filing) --------------------------------


class FilingSummary(BaseModel):
    accession: str = Field(description="Dashed accession number.")
    form: str = Field(description="Form type as filed, e.g. '10-K/A'.")
    base_form: str = Field(description="Form without the amendment suffix, e.g. '10-K'.")
    is_amendment: bool = Field(description="True for '/A' forms.")
    filing_date: date
    acceptance_datetime: datetime | None = Field(description="EDGAR acceptance time (UTC).")
    report_date: date | None = Field(description="Period of report, when the filing has one.")
    items: list[str] = Field(description="8-K item numbers, e.g. ['2.02', '9.01'].")
    primary_document: str | None
    primary_document_url: str | None
    is_xbrl: bool | None
    is_inline_xbrl: bool | None
    size_bytes: int | None
    source_url: str = Field(description="Submissions file this row was read from.")


@dataclass(frozen=True)
class FilingHistory:
    cik: str
    entity_name: str
    filings: list[FilingSummary]  # newest first, unique accessions
    responses: list[HttpResponse]  # main submissions file, then each additional page
    duplicates_removed: int
    conflicting_duplicates: list[str]

    @property
    def urls(self) -> list[str]:
        return [r.url for r in self.responses]

    def retrieved_at(self, url: str) -> datetime:
        return next(r.retrieved_at for r in self.responses if r.url == url)


def _col(values: list[str] | list[int], i: int) -> str | int | None:
    return values[i] if i < len(values) else None


def _rows(cols: FilingColumns, cik: str, source_url: str) -> list[FilingSummary]:
    out: list[FilingSummary] = []
    for i, acc in enumerate(cols.accession_number):
        accession = normalize_accession(acc)
        form = normalize_form(cols.form[i])
        primary = _col(cols.primary_document, i) or None
        accepted = _col(cols.acceptance_date_time, i)
        report = _col(cols.report_date, i)
        items = str(_col(cols.items, i) or "")
        xbrl = _col(cols.is_xbrl, i)
        ixbrl = _col(cols.is_inline_xbrl, i)
        size = _col(cols.size, i)
        out.append(
            FilingSummary(
                accession=accession,
                form=form,
                base_form=base_form(form),
                is_amendment=is_amendment(form),
                filing_date=date.fromisoformat(cols.filing_date[i]),
                acceptance_datetime=datetime.fromisoformat(str(accepted)) if accepted else None,
                report_date=date.fromisoformat(str(report)) if report else None,
                items=[x.strip() for x in items.split(",") if x.strip()],
                primary_document=str(primary) if primary else None,
                primary_document_url=(
                    filing_directory_url(cik, accession) + str(primary) if primary else None
                ),
                is_xbrl=None if xbrl is None else bool(xbrl),
                is_inline_xbrl=None if ixbrl is None else bool(ixbrl),
                size_bytes=None if size is None else int(size),
                source_url=source_url,
            )
        )
    return out


_NO_ACCEPTANCE = datetime.min.replace(tzinfo=UTC)


def _sort_key(f: FilingSummary) -> tuple[date, datetime, str]:
    return (f.filing_date, f.acceptance_datetime or _NO_ACCEPTANCE, f.accession)


def load_filing_history(cik: str, *, ctx: ToolContext) -> FilingHistory | NotFound:
    """Read the complete filing history: the main submissions file plus every additional page
    it lists (SPEC data rule 12). De-duplicates by accession, keeping the first occurrence in
    file order (main file first). Returns NotFound if the CIK has no submissions or if any
    listed page is unavailable: a partial history is never returned."""
    padded = normalize_cik(cik)
    main_url = submissions_url(padded)
    try:
        main = ctx.client.get(main_url)
    except EdgarHTTPError as exc:
        if exc.status == 404:
            return NotFound(
                reason=f"No EDGAR submissions for CIK {padded}", urls_consulted=[main_url]
            )
        raise
    subs = Submissions.model_validate_json(main.body)
    responses = [main]
    rows = _rows(subs.filings.recent, padded, main.url)
    for page in subs.filings.files:
        url = submissions_file_url(page.name)
        try:
            resp = ctx.client.get(url)
        except EdgarHTTPError as exc:
            if exc.status == 404:
                return NotFound(
                    reason=(
                        f"Submissions page {page.name} listed for CIK {padded} is unavailable; "
                        "the filing history would be incomplete"
                    ),
                    urls_consulted=[r.url for r in responses] + [url],
                )
            raise
        responses.append(resp)
        rows += _rows(SubmissionsPage.model_validate_json(resp.body), padded, resp.url)

    seen: dict[str, FilingSummary] = {}
    conflicts: list[str] = []
    for r in rows:
        prev = seen.get(r.accession)
        if prev is None:
            seen[r.accession] = r
        elif prev.model_dump(exclude={"source_url"}) != r.model_dump(exclude={"source_url"}):
            conflicts.append(r.accession)
    filings = sorted(seen.values(), key=_sort_key, reverse=True)
    return FilingHistory(
        cik=padded,
        entity_name=subs.name,
        filings=filings,
        responses=responses,
        duplicates_removed=len(rows) - len(seen),
        conflicting_duplicates=sorted(set(conflicts)),
    )


def _provenance(history: FilingHistory, f: FilingSummary) -> Provenance:
    return Provenance(
        url=f.source_url,
        retrieved_at=history.retrieved_at(f.source_url),
        cik=history.cik,
        accession=f.accession,
        form=f.form,
        filed=f.filing_date,
    )


# --- list_filings -------------------------------------------------------------------------


class ListFilingsInput(BaseModel):
    cik: str = Field(description="CIK, any padding.")
    forms: list[str] | None = Field(
        default=None,
        description="Form types, e.g. ['10-K','10-Q']. Matches amendments of these forms too "
        "unless include_amendments is false.",
    )
    start: date | None = Field(default=None, description="Earliest filing date, inclusive.")
    end: date | None = Field(default=None, description="Latest filing date, inclusive.")
    include_amendments: bool = Field(
        default=True, description="Include '/A' amendments. Default true: nothing is hidden."
    )


class ListFilingsOutput(BaseModel):
    cik: str
    entity_name: str
    filings: list[FilingSummary] = Field(description="Newest first (filing date, acceptance time).")
    total: int = Field(description="Number of filings returned (all matches; no truncation).")
    history_size: int = Field(description="Unique filings in the full history before filtering.")
    pages_merged: list[str] = Field(description="Every submissions file read, main file first.")
    duplicates_removed: int = Field(description="Repeated accessions dropped while merging.")
    conflicting_duplicates: list[str] = Field(
        description="Accessions whose repeated rows disagreed (first occurrence kept)."
    )


def list_filings(
    cik: str,
    forms: list[str] | None = None,
    start: date | None = None,
    end: date | None = None,
    include_amendments: bool = True,
    *,
    ctx: ToolContext,
) -> Result[ListFilingsOutput] | NotFound:
    """List a registrant's filings, newest first, optionally filtered by form and date range.

    Covers the full history: the recent list is merged with every additional submissions file
    and de-duplicated by accession. Sorted by filing date, then acceptance time, newest first.
    Each filing has is_amendment and base_form. `forms=['10-K']` also returns 10-K/A unless
    include_amendments is false (default true, so nothing is hidden). Dates filter on filing
    date, inclusive. Returns NotFound when nothing matches or the history can't be read fully.
    """
    if start is not None and end is not None and start > end:
        raise ValueError(f"start {start} is after end {end}")
    wanted = {normalize_form(f) for f in forms if f.strip()} if forms else None

    history = load_filing_history(cik, ctx=ctx)
    if isinstance(history, NotFound):
        return history

    def keep(f: FilingSummary) -> bool:
        if f.is_amendment and not include_amendments:
            return False
        if wanted is not None and f.form not in wanted and f.base_form not in wanted:
            return False
        if start is not None and f.filing_date < start:
            return False
        return not (end is not None and f.filing_date > end)

    matched = [f for f in history.filings if keep(f)]
    if not matched:
        return NotFound(
            reason=(
                f"None of the {len(history.filings)} filings for CIK {history.cik} match "
                f"forms={sorted(wanted) if wanted else 'any'}, start={start}, end={end}, "
                f"include_amendments={include_amendments}"
            ),
            urls_consulted=history.urls,
        )
    return Result[ListFilingsOutput](
        value=ListFilingsOutput(
            cik=history.cik,
            entity_name=history.entity_name,
            filings=matched,
            total=len(matched),
            history_size=len(history.filings),
            pages_merged=history.urls,
            duplicates_removed=history.duplicates_removed,
            conflicting_duplicates=history.conflicting_duplicates,
        ),
        provenance=[_provenance(history, f) for f in matched],
    )


# --- get_filing (implemented in Phase 1B step 3) -------------------------------------------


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
