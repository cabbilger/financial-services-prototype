from datetime import date
from urllib.parse import parse_qs, urlsplit

import pytest
from hypothesis import given
from hypothesis import strategies as st

from edgar_core import urls
from edgar_core.urls import (
    IdentifierError,
    accession_undashed,
    cik_unpadded,
    normalize_accession,
    normalize_cik,
)

ciks = st.integers(min_value=1, max_value=urls.CIK_MAX)
accession_digits = st.text(alphabet="0123456789", min_size=18, max_size=18)


# --- CIK -------------------------------------------------------------------


@pytest.mark.parametrize("value", [320193, "320193", "0000320193", " 0000320193 ", "00320193"])
def test_cik_forms(value: int | str) -> None:
    assert normalize_cik(value) == "0000320193"
    assert cik_unpadded(value) == "320193"


@pytest.mark.parametrize(
    "value", [0, -5, "0", "", "abc", "32019a", "12345678901", 10**10, True, "CIK320193", "3.2"]
)
def test_cik_rejected(value: int | str) -> None:
    with pytest.raises(IdentifierError):
        normalize_cik(value)


@given(ciks)
def test_cik_roundtrip_int(n: int) -> None:
    padded = normalize_cik(n)
    assert len(padded) == 10
    assert padded.isdigit()
    assert int(padded) == n
    assert cik_unpadded(padded) == str(n)
    assert normalize_cik(cik_unpadded(n)) == padded


@given(ciks, st.integers(min_value=0, max_value=10))
def test_cik_leading_zeros_irrelevant(n: int, extra: int) -> None:
    s = str(n)
    zeros = min(extra, 10 - len(s))
    assert normalize_cik("0" * zeros + s) == normalize_cik(n)


@given(ciks)
def test_cik_idempotent(n: int) -> None:
    p = normalize_cik(n)
    assert normalize_cik(p) == p


# --- Accession -------------------------------------------------------------


def test_accession_forms() -> None:
    assert normalize_accession("0000320193-24-000123") == "0000320193-24-000123"
    assert normalize_accession("000032019324000123") == "0000320193-24-000123"
    assert accession_undashed("0000320193-24-000123") == "000032019324000123"


@pytest.mark.parametrize(
    "value",
    [
        "",
        "0000320193-24-00012",
        "00003201932400012",
        "0000320193-2400-0123",
        "0000320193_24_000123",
        "000032019324000123x",
        "abcdefghij-kl-mnopqr",
        "0000320193-24-0001234",
    ],
)
def test_accession_rejected(value: str) -> None:
    with pytest.raises(IdentifierError):
        normalize_accession(value)


@given(accession_digits)
def test_accession_roundtrip(digits: str) -> None:
    dashed = normalize_accession(digits)
    assert len(dashed) == 20
    assert dashed[10] == "-"
    assert dashed[13] == "-"
    assert accession_undashed(dashed) == digits
    assert normalize_accession(dashed) == dashed
    assert normalize_accession(accession_undashed(dashed)) == dashed


@given(st.text(max_size=25))
def test_accession_never_accepts_garbage(s: str) -> None:
    try:
        out = normalize_accession(s)
    except IdentifierError:
        return
    assert urls._ACCESSION_DASHED.fullmatch(out)  # pyright: ignore[reportPrivateUsage]


# --- Builders --------------------------------------------------------------


def test_ticker_maps() -> None:
    assert urls.ticker_map_url() == "https://www.sec.gov/files/company_tickers.json"
    assert (
        urls.ticker_exchange_map_url() == "https://www.sec.gov/files/company_tickers_exchange.json"
    )


def test_submissions() -> None:
    assert urls.submissions_url(320193) == "https://data.sec.gov/submissions/CIK0000320193.json"
    assert (
        urls.submissions_file_url("CIK0000320193-submissions-001.json")
        == "https://data.sec.gov/submissions/CIK0000320193-submissions-001.json"
    )
    with pytest.raises(IdentifierError):
        urls.submissions_file_url("../etc/passwd")


def test_companyfacts_and_concept() -> None:
    assert (
        urls.companyfacts_url("320193")
        == "https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json"
    )
    assert (
        urls.companyconcept_url(320193, "us-gaap", "AccountsPayableCurrent")
        == "https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/AccountsPayableCurrent.json"
    )
    with pytest.raises(IdentifierError):
        urls.companyconcept_url(320193, "us gaap", "Revenue")
    with pytest.raises(IdentifierError):
        urls.companyconcept_url(320193, "us-gaap", "Revenue/../x")


@pytest.mark.parametrize("period", ["CY2024", "CY2024Q4", "CY2024Q4I", "CY1999Q1"])
def test_frames_valid(period: str) -> None:
    assert urls.frames_url("us-gaap", "Revenues", "USD", period) == (
        f"https://data.sec.gov/api/xbrl/frames/us-gaap/Revenues/USD/{period}.json"
    )


@pytest.mark.parametrize(
    "period",
    ["2024", "CY24", "CY2024Q5", "CY2024Q0", "CY2024I", "CY2024q4", "CY2024Q4II", "FY2024"],
)
def test_frames_bad_period(period: str) -> None:
    with pytest.raises(IdentifierError):
        urls.frames_url("us-gaap", "Revenues", "USD", period)


@pytest.mark.parametrize(
    ("unit", "expected"),
    [
        ("USD", "USD"),
        ("shares", "shares"),
        ("pure", "pure"),
        ("USD/shares", "USD-per-shares"),
        (" USD / shares ", "USD-per-shares"),
        ("USD-per-shares", "USD-per-shares"),
        ("EUR/shares", "EUR-per-shares"),
    ],
)
def test_frame_unit_normalized(unit: str, expected: str) -> None:
    assert urls.normalize_frame_unit(unit) == expected
    assert f"/{expected}/CY2024.json" in urls.frames_url(
        "us-gaap", "EarningsPerShareBasic", unit, "CY2024"
    )


@pytest.mark.parametrize(
    "unit", ["", "USD/shares/x", "USD//shares", "USD%2Fshares", "USD-per-", "a b", "../x"]
)
def test_frame_unit_rejected(unit: str) -> None:
    with pytest.raises(IdentifierError):
        urls.normalize_frame_unit(unit)


unit_part = st.from_regex(r"[A-Za-z0-9_]{1,8}", fullmatch=True)


@given(unit_part, unit_part)
def test_frame_unit_forms_are_equivalent(num: str, den: str) -> None:
    url_form = urls.normalize_frame_unit(f"{num}/{den}")
    assert url_form == f"{num}-per-{den}"
    assert urls.normalize_frame_unit(url_form) == url_form  # idempotent


def test_filing_archive() -> None:
    assert (
        urls.filing_directory_url("0000320193", "0000320193-24-000123")
        == "https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/"
    )
    assert (
        urls.filing_index_json_url(320193, "000032019324000123")
        == "https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/index.json"
    )


def test_full_text_search() -> None:
    url = urls.full_text_search_url(
        '"going concern"',
        forms=["10-K", "10-Q"],
        start=date(2024, 1, 1),
        end=date(2024, 12, 31),
        cik=320193,
        offset=200,
    )
    parts = urlsplit(url)
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == (
        "https://efts.sec.gov/LATEST/search-index"
    )
    assert parse_qs(parts.query) == {
        "q": ['"going concern"'],
        "forms": ["10-K,10-Q"],
        "dateRange": ["custom"],
        "startdt": ["2024-01-01"],
        "enddt": ["2024-12-31"],
        "ciks": ["0000320193"],
        "from": ["200"],
    }
    assert "%20" in url
    assert "+" not in url
    assert "10-K,10-Q" in url  # literal comma, as recorded


def test_full_text_search_minimal_and_invalid() -> None:
    assert urls.full_text_search_url("revenue") == (
        "https://efts.sec.gov/LATEST/search-index?q=revenue"
    )
    with pytest.raises(IdentifierError):
        urls.full_text_search_url("  ")
    with pytest.raises(IdentifierError, match="after"):
        urls.full_text_search_url("x", start=date(2024, 2, 1), end=date(2024, 1, 1))


def test_full_text_search_rejects_start_only() -> None:
    """EDGAR silently ignores a one-sided range (fts_item402_8k_startdt_only.json)."""
    with pytest.raises(IdentifierError, match="both start and end"):
        urls.full_text_search_url("x", start=date(2024, 1, 1))


def test_full_text_search_rejects_end_only() -> None:
    with pytest.raises(IdentifierError, match="both start and end"):
        urls.full_text_search_url("x", end=date(2024, 12, 31))


@pytest.mark.parametrize("offset", [-1, 10_000])
def test_full_text_search_offset_bounds(offset: int) -> None:
    with pytest.raises(IdentifierError, match="offset"):
        urls.full_text_search_url("x", offset=offset)


def test_full_text_search_always_pads_cik() -> None:
    """Unpadded CIKs silently match nothing (fts_item402_ciks_unpadded.json)."""
    assert "ciks=0000730272" in urls.full_text_search_url("x", cik="730272")
    assert "ciks=0000730272" in urls.full_text_search_url("x", cik=730272)
