"""resolve_entity end to end through the real client stack, against the recorded ticker map."""

from __future__ import annotations

import inspect

import pytest

from edgar_core.provenance import NotFound, Result
from edgar_core.tools import TOOLS, ToolContext, resolve_entity
from edgar_core.tools.entity import ResolveEntityOutput, name_tokens, normalize_ticker
from tests.unit.conftest import Harness, recorded_handler

MAP_URL = "https://www.sec.gov/files/company_tickers_exchange.json"


def resolve(harness: Harness, query: str) -> Result[ResolveEntityOutput] | NotFound:
    return resolve_entity(query, ctx=ToolContext(client=harness.client(recorded_handler())))


def found(harness: Harness, query: str) -> Result[ResolveEntityOutput]:
    out = resolve(harness, query)
    assert isinstance(out, Result), out
    return out


@pytest.mark.parametrize("query", ["AAPL", "aapl", " AAPL ", "320193", "0000320193"])
def test_apple(harness: Harness, query: str) -> None:
    r = found(harness, query)
    assert not r.value.ambiguous
    top = r.value.candidates[0]
    assert (top.cik, top.name, top.tickers, top.exchanges) == (
        "0000320193",
        "Apple Inc.",
        ["AAPL"],
        ["Nasdaq"],
    )
    assert top.match in ("ticker", "cik")
    p = r.provenance[0]
    assert p.url == MAP_URL
    assert p.cik == "0000320193"
    assert p.retrieved_at.tzinfo is not None


def test_provenance_per_candidate(harness: Harness) -> None:
    r = found(harness, "apple")
    assert len(r.provenance) == len(r.value.candidates)
    assert [p.cik for p in r.provenance] == [c.cik for c in r.value.candidates]


@pytest.mark.parametrize("query", ["BRK.B", "brk-b", "BRK/B", "BRK.A"])
def test_share_classes(harness: Harness, query: str) -> None:
    top = found(harness, query).value.candidates[0]
    assert top.cik == "0001067983"
    assert {"BRK-A", "BRK-B"} <= set(top.tickers)
    assert top.match == "ticker"


def test_multiple_tickers_grouped(harness: Harness) -> None:
    top = found(harness, "GOOG").value.candidates[0]
    assert top.cik == "0001652044"
    assert {"GOOG", "GOOGL"} <= set(top.tickers)  # real map also lists other share lines
    assert len(top.exchanges) == len(top.tickers)


def test_name_exact_ignores_suffix_and_case(harness: Harness) -> None:
    r = found(harness, "apple inc")
    assert r.value.candidates[0].cik == "0000320193"
    assert r.value.candidates[0].match == "name_exact"


def test_unique_prefix_is_not_ambiguous(harness: Harness) -> None:
    r = found(harness, "berkshire")
    assert not r.value.ambiguous
    assert [c.cik for c in r.value.candidates] == ["0001067983"]


def test_ambiguous_name_returns_ranked_candidates(harness: Harness) -> None:
    r = found(harness, "bank")
    assert r.value.ambiguous
    assert len(r.value.candidates) >= 2
    assert all(c.match == "name_prefix" for c in r.value.candidates[:2])


def test_unique_exact_beats_prefix_matches(harness: Harness) -> None:
    # "Apple" exactly matches "Apple Inc." (suffix ignored) and prefixes other companies' names.
    r = found(harness, "Apple")
    assert not r.value.ambiguous
    assert r.value.candidates[0].cik == "0000320193"
    assert any(c.match == "name_prefix" for c in r.value.candidates[1:])


def test_candidates_capped(harness: Harness) -> None:
    r = found(harness, "bank")
    assert len(r.value.candidates) == 10


def test_suffix_only_query_still_matches(harness: Harness) -> None:
    r = found(harness, "corp")
    assert r.value.ambiguous
    assert all("corp" in c.name.lower() for c in r.value.candidates)


@pytest.mark.parametrize("query", ["ZZZZZQQQ", "9999999999", "no such company xyzzy"])
def test_not_found_is_explicit(harness: Harness, query: str) -> None:
    out = resolve(harness, query)
    assert isinstance(out, NotFound)
    assert out.urls_consulted == [MAP_URL]
    assert "ticker map" in out.reason


def test_empty_query_makes_no_request(harness: Harness) -> None:
    out = resolve(harness, "   ")
    assert isinstance(out, NotFound)
    assert harness.requests == []


def test_works_offline_from_cache(harness: Harness) -> None:
    found(harness, "AAPL")
    offline = harness.client(recorded_handler(), offline=True, user_agent=None)
    r = resolve_entity("AAPL", ctx=ToolContext(client=offline))
    assert isinstance(r, Result)
    assert r.value.candidates[0].cik == "0000320193"
    assert len(harness.requests) == 1


def test_helpers() -> None:
    assert normalize_ticker(" brk.b ") == "BRK-B"
    assert name_tokens("Apple Inc.") == ["apple"]
    assert name_tokens("The Company") == ["the", "company"]  # never reduced to nothing


# --- tool registry ----------------------------------------------------------------


def test_registry_lists_all_nine_tools() -> None:
    assert [t.name for t in TOOLS] == [
        "resolve_entity",
        "list_filings",
        "get_filing",
        "get_document_text",
        "search_full_text",
        "get_fact_series",
        "get_frame",
        "get_offering",
        "query_ledger",
    ]
    assert [t.name for t in TOOLS if t.implemented] == [
        "resolve_entity",
        "list_filings",
        "get_filing",
        "get_fact_series",
    ]


@pytest.mark.parametrize("spec", TOOLS, ids=lambda t: t.name)
def test_tool_signatures_match_input_models(spec: object) -> None:
    from edgar_core.tools.base import ToolSpec

    assert isinstance(spec, ToolSpec)
    params = inspect.signature(spec.func).parameters
    assert "ctx" in params
    assert params["ctx"].kind is inspect.Parameter.KEYWORD_ONLY
    model_fields = set(spec.input_model.model_fields)
    assert {n for n in params if n != "ctx"} == model_fields
    assert spec.description  # model-facing docstring present
    spec.input_model.model_json_schema()
    spec.output_model.model_json_schema()


@pytest.mark.parametrize("spec", [t for t in TOOLS if not t.implemented], ids=lambda t: t.name)
def test_stubs_raise_not_implemented(spec: object, harness: Harness) -> None:
    from edgar_core.tools.base import ToolSpec

    assert isinstance(spec, ToolSpec)
    params = [n for n in inspect.signature(spec.func).parameters if n != "ctx"]
    args = dict.fromkeys(params, "x")
    with pytest.raises(NotImplementedError, match="Phase 1B"):
        spec.func(**args, ctx=ToolContext(client=harness.client(recorded_handler())))
    assert harness.requests == []
