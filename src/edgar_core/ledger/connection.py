"""DuckDB connection helpers."""

from __future__ import annotations

from pathlib import Path

import duckdb

from edgar_core.ledger.schema import create_schema


class LedgerNotFound(FileNotFoundError):
    pass


def init_ledger(path: Path) -> Path:
    """Create the ledger file (and parent directory) and its schema. Idempotent."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path)) as conn:
        create_schema(conn)
    return path


def connect_read_only(path: Path) -> duckdb.DuckDBPyConnection:
    """Open an existing ledger read-only. Writes through this connection raise an error."""
    if not path.exists():
        raise LedgerNotFound(f"No ledger at {path}; run `edgar ledger init` first")
    return duckdb.connect(str(path), read_only=True)
