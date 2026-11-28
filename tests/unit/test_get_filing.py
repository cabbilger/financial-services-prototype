"""get_filing against recorded submissions files and archive indexes."""

from __future__ import annotations

import json
from datetime import date

import httpx

from edgar_core.provenance import NotFound, Result
from edgar_core.tools import ToolContext, get_filing
from edgar_core.tools.filings import GetFilingOutput
from tests.unit.conftest import FIXTURES, Harness, recorded_handler

APPLE = "0000320193"
APPLE_10K = "0000320193-26-000026"
ADM = "0000007084"


def run(
    harness: Harness, cik: str, accession: str, handler: object | None = None
) -> Result[GetFilingOutput] | NotFound:
    client = harness.client(handler or recorded_handler())  # pyright: ignore[reportArgumentType]
    return get_filing(cik, accession, ctx=ToolContext(client=client))


def ok(harness: Harness, cik: str, accession: str) -> GetFilingOutput:
    r = run(harness, cik, accession)
    assert isinstance(r, Result), r
    return r.value


def test_apple_10k(harness: Harness) -> None:
    f = ok(harness, "320193", APPLE_10K)
    assert (f.form, f.base_form, f.is_amendment) == ("10-K", "10-K", False)
    assert f.filing_date == date(2026, 11, 3)
    assert f.report_date == date(2026, 9, 26)
    assert f.acceptance_datetime is not None
    assert f.directory_url == "https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/"
    assert f.index_url == f.directory_url + "index.json"
    assert len(f.documents) == 108
    by_kind: dict[str, list[str]] = {}
    for d in f.documents:
        by_kind.setdefault(d.kind, []).append(d.name)
        assert d.url == f.directory_url + d.name
    assert by_kind["primary"] == ["aapl-20260926.htm"]
    assert by_kind["full_submission"] == [f"{APPLE_10K}.txt"]
    assert sorted(by_kind["index_page"]) == [
        f"{APPLE_10K}-index-headers.html",
        f"{APPLE_10K}-index.html",
    ]
    primary = next(d for d in f.documents if d.kind == "primary")
    assert primary.doc_type == "10-K"
    assert primary.size_bytes == 1650003
    assert primary.url == f.primary_document_url
    assert all(d.doc_type is None for d in f.documents if d.kind != "primary")
    txt = next(d for d in f.documents if d.kind == "full_submission")
    assert txt.size_bytes is None  # the archive reports an empty size for these entries


def test_provenance_cites_submissions_and_index(harness: Harness) -> None:
    r = run(harness, APPLE, APPLE_10K)
    assert isinstance(r, Result)
    assert [p.url for p in r.provenance] == [
        "https://data.sec.gov/submissions/CIK0000320193.json",
        "https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/index.json",
    ]
    assert all(
        (p.cik, p.accession, p.form, p.filed) == (APPLE, APPLE_10K, "10-K", date(2026, 11, 3))
        for p in r.provenance
    )


def test_undashed_accession_accepted(harness: Harness) -> None:
    assert ok(harness, APPLE, "000032019326000026").accession == APPLE_10K


def test_amendment_adm_10ka(harness: Harness) -> None:
    f = ok(harness, ADM, "0000007084-24-000051")
    assert (f.form, f.base_form, f.is_amendment) == ("10-K/A", "10-K", True)
    assert f.report_date == date(2023, 12, 31)


def test_8k_items_adm_non_reliance(harness: Harness) -> None:
    f = ok(harness, ADM, "0000007084-24-000034")
    assert f.form == "8-K"
    assert "4.02" in f.items


def test_reads_only_the_pages_it_needs(harness: Harness) -> None:
    """Repligen's 10-K/A is in its recent list, so the unrecorded page 001 is never read."""
    f = ok(harness, "730272", "0000950170-24-127842")
    assert f.is_amendment
    assert not any("submissions-001" in str(r.url) for r in harness.requests)


def test_accession_of_another_company_is_not_found(harness: Harness) -> None:
    r = run(harness, APPLE, "0000007084-24-000051")  # ADM's 10-K/A
    assert isinstance(r, NotFound)
    assert "not in the filing history of CIK 0000320193" in r.reason
    assert r.urls_consulted == [
        "https://data.sec.gov/submissions/CIK0000320193.json",
        "https://data.sec.gov/submissions/CIK0000320193-submissions-001.json",
    ]


def test_absence_not_inferred_from_partial_history(harness: Harness) -> None:
    r = run(harness, "730272", APPLE_10K)  # not in Repligen's recent list; page 001 unrecorded
    assert isinstance(r, NotFound)
    assert "cannot be confirmed" in r.reason


def test_old_filing_found_on_additional_page(harness: Harness) -> None:
    page = json.loads((FIXTURES / "submissions_CIK0000320193-001.json").read_bytes())
    oldest = page["accessionNumber"][-1]  # 1994, only on page 001; its index is not recorded
    r = run(harness, APPLE, oldest)
    assert isinstance(r, NotFound)
    assert "Archive directory" in r.reason  # found in history, then archive 404
    assert r.urls_consulted[1].endswith("CIK0000320193-submissions-001.json")


def test_missing_archive_directory(harness: Harness) -> None:
    r = run(harness, APPLE, "0000320193-26-000020")  # 10-Q in history; index not recorded
    assert isinstance(r, NotFound)
    assert "does not exist" in r.reason
    assert r.urls_consulted[-1].endswith("/000032019326000020/index.json")


def test_unknown_cik(harness: Harness) -> None:
    r = run(harness, "9999999999", APPLE_10K)
    assert isinstance(r, NotFound)
    assert "No EDGAR submissions" in r.reason


def test_index_for_a_different_directory_is_rejected(harness: Harness) -> None:
    """Synthetic: serve ADM's index.json at Apple's index URL."""
    adm_index = (FIXTURES / "filing_index_0000007084-24-000051.json").read_bytes()
    apple_index = "https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/index.json"

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == apple_index:
            return httpx.Response(200, content=adm_index)
        return recorded_handler()(request)

    r = run(harness, APPLE, APPLE_10K, handler)
    assert isinstance(r, NotFound)
    assert "expected '/Archives/edgar/data/320193/000032019326000026'" in r.reason


def test_works_offline_after_one_run(harness: Harness) -> None:
    ok(harness, APPLE, APPLE_10K)
    offline = harness.client(recorded_handler(), offline=True, user_agent=None)
    r = get_filing(APPLE, APPLE_10K, ctx=ToolContext(client=offline))
    assert isinstance(r, Result)
