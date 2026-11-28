"""Typer CLI: `edgar ...`."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from edgar_core.config import ConfigError, Settings, UserAgentError
from edgar_core.fixtures import FixtureError, record_fixture
from edgar_core.http import DisallowedURLError, EdgarClient, EdgarHTTPError, OfflineCacheMiss
from edgar_core.ledger import init_ledger
from edgar_core.provenance import NotFound
from edgar_core.tools import ToolContext, resolve_entity

app = typer.Typer(no_args_is_help=True, help="EDGAR workbench CLI.", add_completion=False)
ledger_app = typer.Typer(no_args_is_help=True, help="DuckDB ledger commands.")
app.add_typer(ledger_app, name="ledger")

DEFAULT_FIXTURE_DIR = Path("tests") / "fixtures"
_EXPECTED_ERRORS = (
    ConfigError,
    UserAgentError,
    EdgarHTTPError,
    OfflineCacheMiss,
    FixtureError,
    DisallowedURLError,
)


@app.callback()
def main() -> None:
    """EDGAR workbench CLI. Requires SEC_USER_AGENT for any network access."""


def _settings() -> Settings:
    try:
        return Settings.from_env()
    except ConfigError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc


def make_client(settings: Settings) -> EdgarClient:
    """Client factory; tests replace this to inject a mock transport."""
    return EdgarClient(settings)


def _fail(exc: Exception) -> typer.Exit:
    typer.echo(f"error: {exc}", err=True)
    return typer.Exit(1)


# --- implemented --------------------------------------------------------------


@app.command()
def resolve(
    query: Annotated[str, typer.Argument(help="Ticker, CIK, or company name.")],
    as_json: Annotated[bool, typer.Option("--json", help="Print the full Result as JSON.")] = False,
) -> None:
    """Resolve a ticker, CIK or company name to a CIK, with provenance."""
    settings = _settings()
    try:
        with make_client(settings) as client:
            outcome = resolve_entity(query, ctx=ToolContext(client=client))
    except _EXPECTED_ERRORS as exc:
        raise _fail(exc) from exc

    if isinstance(outcome, NotFound):
        typer.echo(outcome.model_dump_json(indent=2) if as_json else f"not found: {outcome.reason}")
        raise typer.Exit(1)
    if as_json:
        typer.echo(outcome.model_dump_json(indent=2))
        return

    out = outcome.value
    if out.ambiguous:
        typer.echo(f"ambiguous: {len(out.candidates)} candidates for {out.query!r}")
    for c, p in zip(out.candidates, outcome.provenance, strict=True):
        listings = ", ".join(
            f"{t} ({e})" if e else t for t, e in zip(c.tickers, c.exchanges, strict=True)
        )
        typer.echo(f"{c.cik}  {c.name}  [{listings}]  match={c.match}")
        if not out.ambiguous:
            typer.echo(f"  source: {p.url}")
            typer.echo(f"  retrieved_at: {p.retrieved_at.isoformat()}")
    if out.ambiguous:
        p = outcome.provenance[0]
        typer.echo(f"source: {p.url} (retrieved_at {p.retrieved_at.isoformat()})")


@app.command("record-fixture")
def record_fixture_cmd(
    url: Annotated[str, typer.Argument(help="An https://*.sec.gov URL to fetch live.")],
    name: Annotated[str, typer.Argument(help="File name to save under the fixture directory.")],
    directory: Annotated[
        Path, typer.Option("--dir", help="Fixture directory.")
    ] = DEFAULT_FIXTURE_DIR,
    force: Annotated[bool, typer.Option("--force", help="Overwrite an existing fixture.")] = False,
    allow_404: Annotated[
        bool, typer.Option("--allow-404", help="Record a 404 as evidence (empty body).")
    ] = False,
) -> None:
    """Fetch a URL live (with full compliance) and save it as a test fixture. Manual use only."""
    try:
        path = record_fixture(
            url,
            name,
            settings=_settings(),
            directory=directory,
            overwrite=force,
            allow_not_found=allow_404,
        )
    except _EXPECTED_ERRORS as exc:
        raise _fail(exc) from exc
    typer.echo(f"saved {path} ({path.stat().st_size} bytes)")


@ledger_app.command("init")
def ledger_init(
    path: Annotated[
        Path | None, typer.Option("--path", help="Ledger file (default: EDGAR_LEDGER_PATH).")
    ] = None,
) -> None:
    """Create the DuckDB ledger schema (idempotent)."""
    target = path or _settings().ledger_path
    init_ledger(target)
    typer.echo(f"ledger schema ready at {target}")


# --- stubs (Phase 1B) ---------------------------------------------------------

_STUBS = {
    "filings": "List a company's filings.",
    "facts": "Show an XBRL fact series for a company.",
    "frame": "Show one XBRL fact across companies for a period.",
    "doc": "Print a filing document's text.",
    "search": "Full-text search of filings.",
    "offering": "Parse a Form D / Form C offering.",
    "load": "Load EDGAR data into the ledger.",
    "sql": "Run a read-only SQL query on the ledger.",
}


def _make_stub(name: str, help_text: str) -> None:
    @app.command(
        name,
        help=f"{help_text} (not implemented yet)",
        context_settings={"allow_extra_args": True, "ignore_unknown_options": True},
    )
    def _stub() -> None:
        typer.echo(f"edgar {name}: not implemented yet")
        raise typer.Exit(1)


for _name, _help in _STUBS.items():
    _make_stub(_name, _help)
