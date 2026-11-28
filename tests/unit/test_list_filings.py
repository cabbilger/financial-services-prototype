"""list_filings against recorded submissions files, through the real client stack."""

from __future__ import annotations

import itertools
import json
from datetime import date

import httpx
import pytest

from edgar_core.provenance import NotFound, Result
from edgar_core.tools import ToolContext, list_filings
from edgar_core.tools.filings import ListFilingsOutput, base_form, is_amendment
from tests.unit.conftest import FIXTURES, Harness, recorded_handler

APPLE = "0000320193"
ADM = "0000007084"
APPLE_MAIN = "https://data.sec.gov/submissions/CIK0000320193.json"
APPLE_PAGE = "https://data.sec.gov/submissions/CIK0000320193-submissions-001.json"


def run(harness: Harness, cik: str, **kw: object) -> Result[ListFilingsOutput] | NotFound:
    ctx = ToolContext(client=harness.client(recorded_handler()))
    return list_filings(cik, ctx=ctx, **kw)  # pyright: ignore[reportArgumentType]


def ok(harness: Harness, cik: str, **kw: object) -> ListFilingsOutput:
    r = run(harness, cik, **kw)
    assert isinstance(r, Result), r
    return r.value


# --- merging and ordering --------------------------------------------------------------


def test_apple_full_history_merges_every_page(harness: Harness) -> None:
    out = ok(harness, "320193")
    assert out.pages_merged == [APPLE_MAIN, APPLE_PAGE]
    assert out.history_size == out.total == 2286  # 1008 recent + 1278 on page 001
    assert out.duplicates_removed == 0
    assert out.conflicting_duplicates == []
    assert out.filings[-1].filing_date == date(1994, 1, 26)  # oldest comes from page 001
    assert out.filings[-1].source_url == APPLE_PAGE
    assert out.filings[0].source_url == APPLE_MAIN


def test_adm_merges_two_additional_pages(harness: Harness) -> None:
    out = ok(harness, ADM)
    assert len(out.pages_merged) == 3
    assert out.history_size == 4436  # 1001 + 2000 + 1435
    assert out.filings[-1].filing_date == date(1994, 2, 9)


def test_sorted_newest_first_by_date_then_acceptance(harness: Harness) -> None:
    fs = ok(harness, APPLE).filings
    keys = [(f.filing_date, f.acceptance_datetime) for f in fs]
    for (d1, a1), (d2, a2) in itertools.pairwise(keys):
        assert d1 >= d2
        if d1 == d2 and a1 is not None and a2 is not None:
            assert a1 >= a2


def test_acceptance_time_and_fields(harness: Harness) -> None:
    tenk = next(f for f in ok(harness, APPLE, forms=["10-K"]).filings if f.form == "10-K")
    assert tenk.accession == "0000320193-26-000026"
    assert tenk.acceptance_datetime is not None
    assert tenk.acceptance_datetime.tzinfo is not None
    assert tenk.primary_document == "aapl-20260926.htm"
    assert tenk.primary_document_url == (
        "https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm"
    )
    assert tenk.report_date == date(2026, 9, 26)
    assert tenk.is_inline_xbrl is True
    assert not tenk.is_amendment


def test_8k_items_parsed(harness: Harness) -> None:
    fs = ok(harness, APPLE, forms=["8-K"]).filings
    assert any("2.02" in f.items for f in fs)
    assert all(isinstance(i, str) for f in fs for i in f.items)


# --- amendments ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("form", "amend", "base"),
    [
        ("10-K/A", True, "10-K"),
        ("10-K", False, "10-K"),
        ("SC 13G/A", True, "SC 13G"),
        ("DEFA14A", False, "DEFA14A"),
    ],
)
def test_amendment_helpers(form: str, amend: bool, base: str) -> None:
    assert is_amendment(form) is amend
    assert base_form(form) == base


def test_amendments_included_by_default(harness: Harness) -> None:
    out = ok(harness, APPLE, forms=["10-K"])
    forms = {f.form for f in out.filings}
    assert forms == {"10-K", "10-K/A"}
    assert all(f.is_amendment == (f.form == "10-K/A") for f in out.filings)
    assert {f.base_form for f in out.filings} == {"10-K"}


def test_amendments_can_be_excluded(harness: Harness) -> None:
    out = ok(harness, APPLE, forms=["10-K"], include_amendments=False)
    assert {f.form for f in out.filings} == {"10-K"}
    everything = ok(harness, APPLE)
    no_amend = ok(harness, APPLE, include_amendments=False)
    assert no_amend.total == everything.total - sum(f.is_amendment for f in everything.filings)


def test_explicit_amendment_form(harness: Harness) -> None:
    out = ok(harness, ADM, forms=["10-K/A"])
    assert {f.form for f in out.filings} == {"10-K/A"}
    assert "0000007084-24-000051" in {f.accession for f in out.filings}  # restatement 10-K/A


def test_form_matching_is_case_and_space_insensitive(harness: Harness) -> None:
    assert ok(harness, APPLE, forms=[" 10-k "]).total == ok(harness, APPLE, forms=["10-K"]).total


# --- dates ---------------------------------------------------------------------------------


def test_date_range_is_inclusive_on_filing_date(harness: Harness) -> None:
    out = ok(harness, APPLE, start=date(2026, 11, 3), end=date(2026, 11, 3))
    assert {f.filing_date for f in out.filings} == {date(2026, 11, 3)}
    assert "0000320193-26-000026" in {f.accession for f in out.filings}


def test_start_after_end_is_an_error(harness: Harness) -> None:
    with pytest.raises(ValueError, match="after"):
        run(harness, APPLE, start=date(2025, 1, 2), end=date(2025, 1, 1))


# --- provenance ----------------------------------------------------------------------------


def test_provenance_per_filing(harness: Harness) -> None:
    r = run(harness, APPLE, forms=["10-K"])
    assert isinstance(r, Result)
    assert len(r.provenance) == len(r.value.filings)
    for p, f in zip(r.provenance, r.value.filings, strict=True):
        assert (p.url, p.cik, p.accession, p.form, p.filed) == (
            f.source_url,
            APPLE,
            f.accession,
            f.form,
            f.filing_date,
        )


# --- explicit absence ------------------------------------------------------------------------


def test_unknown_cik_is_not_found(harness: Harness) -> None:
    r = run(harness, "9999999999")
    assert isinstance(r, NotFound)
    assert "No EDGAR submissions" in r.reason


def test_missing_listed_page_returns_not_found_not_partial(harness: Harness) -> None:
    """Repligen lists page 001, which is not recorded (the handler returns 404)."""
    r = run(harness, "730272")
    assert isinstance(r, NotFound)
    assert "incomplete" in r.reason
    assert r.urls_consulted[-1].endswith("CIK0000730272-submissions-001.json")


def test_no_match_is_not_found(harness: Harness) -> None:
    r = run(harness, APPLE, forms=["NO-SUCH-FORM"])
    assert isinstance(r, NotFound)
    assert "2286 filings" in r.reason
    assert r.urls_consulted == [APPLE_MAIN, APPLE_PAGE]


# --- de-duplication (synthetic: Apple's real pages contain no repeated accession) --------------


def test_duplicate_accessions_across_pages(harness: Harness) -> None:
    main = json.loads((FIXTURES / "submissions_CIK0000320193.json").read_bytes())
    page = json.loads((FIXTURES / "submissions_CIK0000320193-001.json").read_bytes())
    recent = main["filings"]["recent"]
    # Append two rows from the main file to page 001: one identical, one with a changed form.
    for i, form in ((0, None), (1, "8-K/A")):
        for col in page:
            if col in recent:
                page[col].append(recent[col][i])
        if form:
            page["form"][-1] = form

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == APPLE_PAGE:
            return httpx.Response(200, content=json.dumps(page).encode())
        return recorded_handler()(request)

    out = list_filings(APPLE, ctx=ToolContext(client=harness.client(handler)))
    assert isinstance(out, Result)
    v = out.value
    assert v.duplicates_removed == 2
    assert v.history_size == 2286
    assert v.conflicting_duplicates == [normalize(recent["accessionNumber"][1])]
    kept = next(f for f in v.filings if f.accession == normalize(recent["accessionNumber"][1]))
    assert kept.source_url == APPLE_MAIN  # first occurrence (main file) wins
    assert kept.form == recent["form"][1]


def normalize(acc: str) -> str:
    from edgar_core.urls import normalize_accession

    return normalize_accession(acc)


def test_works_offline_after_one_run(harness: Harness) -> None:
    ok(harness, APPLE)
    offline = harness.client(recorded_handler(), offline=True, user_agent=None)
    r = list_filings(APPLE, ctx=ToolContext(client=offline))
    assert isinstance(r, Result)
    assert r.value.total == 2286
