"""Live smoke tests against SEC EDGAR. Run only with EDGAR_LIVE_TESTS=1 and SEC_USER_AGENT set.

    EDGAR_LIVE_TESTS=1 uv run pytest tests/live

These make three to four real requests through the compliant client (rate limited, cached in a
temporary directory). Never run in CI.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from edgar_core.config import Settings
from edgar_core.http import EdgarClient
from edgar_core.models import CompanyFacts, Submissions, TickerExchangeMap
from edgar_core.provenance import Result
from edgar_core.tools import ToolContext, resolve_entity
from edgar_core.urls import companyfacts_url, submissions_url, ticker_exchange_map_url

pytestmark = pytest.mark.skipif(
    os.environ.get("EDGAR_LIVE_TESTS") != "1", reason="set EDGAR_LIVE_TESTS=1 to run live tests"
)

APPLE = "0000320193"


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[EdgarClient]:
    tmp: Path = tmp_path_factory.mktemp("live")
    settings = Settings.from_env().model_copy(
        update={"cache_dir": tmp / "cache", "log_file": tmp / "requests.jsonl", "offline": False}
    )
    with EdgarClient(settings) as c:
        yield c


def test_ticker_map(client: EdgarClient) -> None:
    resp = client.get(ticker_exchange_map_url())
    entries = TickerExchangeMap.model_validate_json(resp.body).entries()
    assert any(e.ticker == "AAPL" and e.cik == APPLE for e in entries)
    outcome = resolve_entity("AAPL", ctx=ToolContext(client=client))
    assert isinstance(outcome, Result)
    assert outcome.value.candidates[0].cik == APPLE


def test_submissions(client: EdgarClient) -> None:
    sub = Submissions.model_validate_json(client.get(submissions_url(APPLE)).body)
    assert sub.cik == APPLE
    assert "AAPL" in sub.tickers
    assert len(sub.filings.recent) > 0


def test_companyfacts(client: EdgarClient) -> None:
    cf = CompanyFacts.model_validate_json(client.get(companyfacts_url(APPLE)).body)
    assert cf.cik_padded == APPLE
    assert "us-gaap" in cf.facts
