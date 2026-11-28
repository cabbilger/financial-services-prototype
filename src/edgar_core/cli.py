"""Typer CLI: `edgar ...`."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from edgar_core.config import ConfigError, Settings, UserAgentError
from edgar_core.fixtures import FixtureError, record_fixture
from edgar_core.http import EdgarHTTPError, OfflineCacheMiss

app = typer.Typer(no_args_is_help=True, help="EDGAR workbench CLI.", add_completion=False)

DEFAULT_FIXTURE_DIR = Path("tests") / "fixtures"
_EXPECTED_ERRORS = (
    ConfigError,
    UserAgentError,
    EdgarHTTPError,
    OfflineCacheMiss,
    FixtureError,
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


def _fail(exc: Exception) -> typer.Exit:
    typer.echo(f"error: {exc}", err=True)
    return typer.Exit(1)


@app.command("record-fixture")
def record_fixture_cmd(
    url: Annotated[str, typer.Argument(help="An https://*.sec.gov URL to fetch live.")],
    name: Annotated[str, typer.Argument(help="File name to save under the fixture directory.")],
    directory: Annotated[
        Path, typer.Option("--dir", help="Fixture directory.")
    ] = DEFAULT_FIXTURE_DIR,
    force: Annotated[bool, typer.Option("--force", help="Overwrite an existing fixture.")] = False,
) -> None:
    """Fetch a URL live (with full compliance) and save it as a test fixture. Manual use only."""
    try:
        path = record_fixture(url, name, settings=_settings(), directory=directory, overwrite=force)
    except _EXPECTED_ERRORS as exc:
        raise _fail(exc) from exc
    typer.echo(f"saved {path} ({path.stat().st_size} bytes)")
