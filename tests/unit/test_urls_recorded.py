"""Every builder must reproduce, byte for byte, the URL a fixture was recorded from.

This ties the URL builders to responses EDGAR actually served, rather than to assumptions.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date

import pytest

from edgar_core import urls
from edgar_core.fixtures import load_fixture_meta
from tests.unit.conftest import FIXTURES, Harness, recorded_handler

Q = '"Item 4.02"'
PER_SHARE_TAG = "IncomeLossFromDiscontinuedOperationsNetOfTaxPerBasicShare"
RD_TAG = "ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost"
REPLIGEN_REV = "RevenueFromContractWithCustomerIncludingAssessedTax"

CASES: list[tuple[str, Callable[[], str]]] = [
    ("company_tickers.json", urls.ticker_map_url),
    ("company_tickers_exchange.json", urls.ticker_exchange_map_url),
    ("submissions_CIK0000320193.json", lambda: urls.submissions_url(320193)),
    (
        "submissions_CIK0000320193-001.json",
        lambda: urls.submissions_file_url("CIK0000320193-submissions-001.json"),
    ),
    ("submissions_CIK0000730272.json", lambda: urls.submissions_url("730272")),
    ("companyfacts_CIK0002098707.json", lambda: urls.companyfacts_url(2098707)),
    (
        f"companyconcept_CIK0000730272_{REPLIGEN_REV}.json",
        lambda: urls.companyconcept_url(730272, "us-gaap", REPLIGEN_REV),
    ),
    (
        "companyconcept_CIK0000320193_EarningsPerShareBasic.json",
        lambda: urls.companyconcept_url("0000320193", "us-gaap", "EarningsPerShareBasic"),
    ),
    (
        "filing_index_0000950170-24-127842.json",
        lambda: urls.filing_index_json_url(730272, "000095017024127842"),
    ),
    (
        "filing_index_0000320193-26-000026.json",
        lambda: urls.filing_index_json_url("0000320193", "0000320193-26-000026"),
    ),
    (
        f"frames_{RD_TAG}_USD_CY2023.json",
        lambda: urls.frames_url("us-gaap", RD_TAG, "USD", "CY2023"),
    ),
    (
        "frames_InventoryLIFOReserve_USD_CY2023Q4I.json",
        lambda: urls.frames_url("us-gaap", "InventoryLIFOReserve", "USD", "CY2023Q4I"),
    ),
    (
        "frames_Revenues_USD_CY2023Q4.json",
        lambda: urls.frames_url("us-gaap", "Revenues", "USD", "CY2023Q4"),
    ),
    (
        f"frames_{PER_SHARE_TAG}_USD-per-shares_CY2023.json",
        lambda: urls.frames_url("us-gaap", PER_SHARE_TAG, "USD/shares", "CY2023"),
    ),
    (
        "fts_item402_8k_2024q1.json",
        lambda: urls.full_text_search_url(
            Q, forms=["8-K"], start=date(2024, 1, 1), end=date(2024, 3, 31)
        ),
    ),
    (
        "fts_item402_ciks_padded.json",
        lambda: urls.full_text_search_url(Q, forms=["8-K", "10-K"], cik=730272),
    ),
    (
        "fts_item402_forms_or.json",
        lambda: urls.full_text_search_url(Q, forms=["8-K", "S-1"], cik="1131903"),
    ),
]


def _canonical(url: str) -> tuple[str, list[str]]:
    """Base URL plus the raw `key=value` pairs, sorted: parameter order is irrelevant to EDGAR,
    but each pair must be encoded exactly as recorded (`%20`, literal commas)."""
    base, _, query = url.partition("?")
    return base, sorted(query.split("&")) if query else []


@pytest.mark.parametrize(("fixture", "build"), CASES, ids=[c[0][:60] for c in CASES])
def test_builder_reproduces_recorded_url(fixture: str, build: Callable[[], str]) -> None:
    assert _canonical(build()) == _canonical(load_fixture_meta(FIXTURES / fixture).url)


def test_recorded_lookup_is_exact_for_builder_urls(harness: Harness) -> None:
    """Fixtures whose recorded parameter order matches the builder are served directly."""
    client = harness.client(recorded_handler())
    r = client.get(
        urls.full_text_search_url(Q, forms=["8-K"], start=date(2024, 1, 1), end=date(2024, 3, 31))
    )
    assert r.json_body()["hits"]["total"]["value"] == 68


@pytest.mark.parametrize("unit", ["USD/shares", "USD-per-shares"])
def test_per_share_frame_fetchable_from_either_unit_form(harness: Harness, unit: str) -> None:
    client = harness.client(recorded_handler())
    r = client.get(urls.frames_url("us-gaap", PER_SHARE_TAG, unit, "CY2023"))
    assert r.status == 200
    assert r.json_body()["uom"] == "USD/shares"


def test_counter_examples_are_unreachable_from_the_builder() -> None:
    """The recorded URLs EDGAR ignores (one-sided dates) or answers with nothing (unpadded
    CIK) cannot be produced by the builder."""
    one_sided = load_fixture_meta(FIXTURES / "fts_item402_8k_startdt_only.json").url
    unpadded = load_fixture_meta(FIXTURES / "fts_item402_ciks_unpadded.json").url
    with pytest.raises(urls.IdentifierError, match="both start and end"):
        urls.full_text_search_url(Q, forms=["8-K"], start=date(2024, 1, 1))
    built = urls.full_text_search_url(Q, forms=["8-K", "10-K"], cik=730272)
    assert built != unpadded
    assert "ciks=0000730272" in built
    assert "ciks=730272" in unpadded
    assert "startdt=2024-01-01" in one_sided
    assert "enddt" not in one_sided
