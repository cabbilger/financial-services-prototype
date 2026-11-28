"""Models validated against real, recorded EDGAR responses (tests/fixtures)."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from edgar_core.fixtures import load_fixture_meta
from edgar_core.models import (
    CompanyFacts,
    FilingIndex,
    Submissions,
    SubmissionsPage,
    TickerExchangeMap,
    TickerMap,
)
from edgar_core.urls import normalize_accession
from tests.unit.conftest import FIXTURES, fixture_bytes


def test_every_fixture_has_matching_provenance_sidecar() -> None:
    import hashlib

    data_files = [
        p for p in FIXTURES.iterdir() if p.suffix == ".json" and not p.name.endswith(".meta.json")
    ]
    assert data_files
    for p in data_files:
        meta = load_fixture_meta(p)
        assert meta.url.startswith("https://")
        assert meta.status in (200, 404), p.name
        if meta.status == 404:
            assert meta.size == 0, p.name  # recorded absence: empty body
        assert meta.sha256 == hashlib.sha256(p.read_bytes()).hexdigest(), p.name


# --- ticker maps ---------------------------------------------------------------


def test_ticker_exchange_map() -> None:
    m = TickerExchangeMap.model_validate_json(fixture_bytes("company_tickers_exchange.json"))
    entries = m.entries()
    assert len(entries) == len(m.data) > 1000
    apple = [e for e in entries if e.ticker == "AAPL"]
    assert [(e.cik, e.name, e.exchange) for e in apple] == [("0000320193", "Apple Inc.", "Nasdaq")]
    assert any(e.exchange is None for e in entries)  # real data has rows without an exchange
    assert all(len(e.cik) == 10 for e in entries)


def test_ticker_exchange_map_reads_columns_by_name() -> None:
    payload = {"fields": ["ticker", "exchange", "cik", "name"], "data": [["X", None, 1, "Co"]]}
    [e] = TickerExchangeMap.model_validate(payload).entries()
    assert (e.cik, e.name, e.ticker, e.exchange) == ("0000000001", "Co", "X", None)
    with pytest.raises(ValidationError, match="missing fields"):
        TickerExchangeMap.model_validate({"fields": ["cik", "name"], "data": []})


def test_ticker_map() -> None:
    m = TickerMap.model_validate_json(fixture_bytes("company_tickers.json"))
    entries = m.entries()
    assert len(entries) > 1000
    aapl = next(e for e in entries if e.ticker == "AAPL")
    assert aapl.cik == "0000320193"
    assert aapl.title == "Apple Inc."


# --- submissions ---------------------------------------------------------------


def test_submissions_profile_and_recent() -> None:
    s = Submissions.model_validate_json(fixture_bytes("submissions_CIK0000320193.json"))
    assert s.cik == "0000320193"
    assert s.name == "Apple Inc."
    assert "AAPL" in s.tickers
    assert s.fiscal_year_end is not None
    assert len(s.fiscal_year_end) == 4
    recent = s.filings.recent
    assert len(recent) > 0
    assert len(recent.form) == len(recent.filing_date) == len(recent)
    for acc in recent.accession_number[:50]:
        assert normalize_accession(acc) == acc  # stored dashed
    assert "10-K" in recent.form
    extra = s.model_extra or {}
    assert "addresses" in extra  # unknown fields are kept, not rejected


def test_submissions_history_is_split_across_files() -> None:
    """SPEC data rule 12: `filings.recent` is truncated; older filings are in `filings.files`."""
    s = Submissions.model_validate_json(fixture_bytes("submissions_CIK0000320193.json"))
    assert s.filings.files
    first = s.filings.files[0]
    assert first.name == "CIK0000320193-submissions-001.json"
    page = SubmissionsPage.model_validate_json(fixture_bytes("submissions_CIK0000320193-001.json"))
    assert len(page) == first.filing_count
    assert min(page.filing_date) == first.filing_from
    assert max(page.filing_date) == first.filing_to
    assert max(page.filing_date) < min(s.filings.recent.filing_date)


def test_filing_columns_must_align() -> None:
    raw = json.loads(fixture_bytes("submissions_CIK0000320193-001.json"))
    raw["form"] = raw["form"][:-1]
    with pytest.raises(ValidationError, match="unequal lengths"):
        SubmissionsPage.model_validate(raw)


# --- companyfacts --------------------------------------------------------------


def test_companyfacts() -> None:
    cf = CompanyFacts.model_validate_json(fixture_bytes("companyfacts_CIK0002098707.json"))
    assert cf.cik_padded == "0002098707"
    assert cf.entity_name
    assert "us-gaap" in cf.facts
    facts = [
        f
        for tags in cf.facts.values()
        for concept in tags.values()
        for unit_facts in concept.units.values()
        for f in unit_facts
    ]
    assert facts
    assert any(f.is_instant for f in facts)  # balance-sheet style: no start
    assert any(not f.is_instant for f in facts)  # duration
    for f in facts:
        assert isinstance(f.val, Decimal)
        assert isinstance(f.filed, date)
        assert normalize_accession(f.accn) == f.accn
        if f.start is not None:
            assert f.start <= f.end
    units = {u for tags in cf.facts.values() for c in tags.values() for u in c.units}
    assert {"USD", "shares"} <= units


def test_companyfacts_concept_lookup() -> None:
    cf = CompanyFacts.model_validate_json(fixture_bytes("companyfacts_CIK0002098707.json"))
    tax, tag = next((t, g) for t, tags in cf.facts.items() for g in tags)
    assert cf.concept(tax, tag) is cf.facts[tax][tag]
    assert cf.concept("us-gaap", "NoSuchTag") is None
    assert cf.concept("no-such-taxonomy", "X") is None


def test_fact_values_are_exact() -> None:
    from edgar_core.models import Fact

    f = Fact.model_validate_json(
        '{"end":"2024-12-31","val":0.1,"accn":"0000000001-24-000001","filed":"2025-02-01"}'
    )
    assert f.val == Decimal("0.1")
    assert f.is_instant


# --- filing index ----------------------------------------------------------------


def test_filing_index() -> None:
    idx = FilingIndex.model_validate_json(fixture_bytes("filing_index_0000320193-26-000026.json"))
    d = idx.directory
    assert d.name == "/Archives/edgar/data/320193/000032019326000026"
    assert d.parent_dir == "/Archives/edgar/data/320193"
    names = [i.name for i in d.item]
    assert "0000320193-26-000026.txt" in names
    assert any(n.endswith(".htm") for n in names)
    assert all(i.last_modified for i in d.item)
