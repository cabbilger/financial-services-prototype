"""query_ledger (Phase 1A: signature only)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from edgar_core.provenance import NotFound, Result
from edgar_core.tools.base import ToolContext


class QueryLedgerInput(BaseModel):
    sql: str = Field(min_length=1, description="A single read-only SELECT statement.")


class QueryLedgerOutput(BaseModel):
    columns: list[str]
    rows: list[list[Any]]
    truncated: bool


def query_ledger(sql: str, *, ctx: ToolContext) -> Result[QueryLedgerOutput] | NotFound:
    """Run a read-only SQL query against the local DuckDB ledger.

    Tables: companies, filings, facts (one row per fact occurrence), documents; view
    facts_dedup. Every row has source_url and retrieved_at; select them to cite results.
    The connection is read-only, so writes fail.
    """
    raise NotImplementedError("query_ledger is implemented in Phase 1B")
