"""CLI tests with Typer's runner; the client factory is replaced by one serving fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from edgar_core import cli
from edgar_core.config import Settings
from edgar_core.http import EdgarClient
from tests.unit.conftest import Harness, recorded_handler

runner = CliRunner()


@pytest.fixture
def patched(harness: Harness, monkeypatch: pytest.MonkeyPatch) -> Harness:
    def make_client(settings: Settings) -> EdgarClient:
        return harness.client(
            recorded_handler(), settings=harness.settings(offline=settings.offline)
        )

    monkeypatch.setattr(cli, "make_client", make_client)
    return harness


def test_resolve_text(patched: Harness) -> None:
    r = runner.invoke(cli.app, ["resolve", "AAPL"])
    assert r.exit_code == 0, r.output
    assert "0000320193  Apple Inc.  [AAPL (Nasdaq)]  match=ticker" in r.output
    assert "source: https://www.sec.gov/files/company_tickers_exchange.json" in r.output
    assert "retrieved_at:" in r.output


def test_resolve_json(patched: Harness) -> None:
    r = runner.invoke(cli.app, ["resolve", "AAPL", "--json"])
    assert r.exit_code == 0, r.output
    data = json.loads(r.output)
    assert data["value"]["candidates"][0]["cik"] == "0000320193"
    assert data["provenance"][0]["url"].endswith("company_tickers_exchange.json")


def test_resolve_ambiguous(patched: Harness) -> None:
    r = runner.invoke(cli.app, ["resolve", "bank"])
    assert r.exit_code == 0
    assert r.output.startswith("ambiguous:")


def test_resolve_not_found(patched: Harness) -> None:
    r = runner.invoke(cli.app, ["resolve", "ZZZZZQQQ"])
    assert r.exit_code == 1
    assert "not found:" in r.output


def test_resolve_offline_miss_is_clean_error(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        cli,
        "make_client",
        lambda _s: harness.client(recorded_handler(), offline=True),  # pyright: ignore[reportUnknownLambdaType, reportUnknownArgumentType]
    )
    r = runner.invoke(cli.app, ["resolve", "AAPL"])
    assert r.exit_code == 1
    assert "Offline mode" in r.output


def test_resolve_without_user_agent_is_clean_error(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        cli,
        "make_client",
        lambda _s: harness.client(recorded_handler(), user_agent=None),  # pyright: ignore[reportUnknownLambdaType, reportUnknownArgumentType]
    )
    r = runner.invoke(cli.app, ["resolve", "AAPL"])
    assert r.exit_code == 1
    assert "SEC_USER_AGENT is not set" in r.output
    assert harness.requests == []


@pytest.mark.parametrize(
    "cmd", ["filings", "facts", "frame", "doc", "search", "offering", "load", "sql"]
)
def test_stubs(cmd: str) -> None:
    r = runner.invoke(cli.app, [cmd, "anything", "--flag"])
    assert r.exit_code == 1
    assert f"edgar {cmd}: not implemented yet" in r.output


def test_ledger_init(tmp_path: Path) -> None:
    target = tmp_path / "x" / "ledger.duckdb"
    r = runner.invoke(cli.app, ["ledger", "init", "--path", str(target)])
    assert r.exit_code == 0, r.output
    assert target.exists()


def test_record_fixture_refuses_non_sec(tmp_path: Path) -> None:
    r = runner.invoke(
        cli.app, ["record-fixture", "https://example.com/x", "x.json", "--dir", str(tmp_path)]
    )
    assert r.exit_code == 1
    assert "SEC hosts" in r.output
