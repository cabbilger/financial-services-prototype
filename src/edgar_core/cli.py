"""Typer CLI (filled in later steps)."""

import typer

app = typer.Typer(no_args_is_help=True, help="EDGAR workbench CLI.")


@app.callback()
def main() -> None:
    """EDGAR workbench CLI."""
