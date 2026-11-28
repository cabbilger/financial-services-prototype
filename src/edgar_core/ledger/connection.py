"""DuckDB connection helpers.

`read_only=True` only protects the database file itself. It does NOT stop SQL from reading host
files (`read_csv('/etc/passwd')`), writing files (`COPY ... TO`), attaching other databases,
installing extensions, or making HTTP requests. The read-only helper therefore also disables
external access and extension loading, then locks the configuration so SQL cannot re-enable
them. This is the connection `query_ledger` (agent-facing SQL) must use.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from edgar_core.ledger.schema import create_schema

# Applied at connect time; `lock_configuration` must stay last-applied so nothing can be changed
# afterwards via `SET`.
SANDBOX_CONFIG: dict[str, str | bool | int | float | list[str]] = {
    "enable_external_access": False,  # no file, HTTP or ATTACH access outside the ledger
    "autoload_known_extensions": False,
    "autoinstall_known_extensions": False,
    "allow_community_extensions": False,
    "lock_configuration": True,
}


class LedgerNotFound(FileNotFoundError):
    pass


def init_ledger(path: Path) -> Path:
    """Create the ledger file (and parent directory) and its schema. Idempotent."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path)) as conn:
        create_schema(conn)
    return path


def connect_read_only(path: Path) -> duckdb.DuckDBPyConnection:
    """Open an existing ledger read-only and sandboxed.

    Writes, host-file reads/writes, network access, ATTACH, extension install/load and
    configuration changes all raise `duckdb.Error`.
    """
    if not path.exists():
        raise LedgerNotFound(f"No ledger at {path}; run `edgar ledger init` first")
    return duckdb.connect(str(path), read_only=True, config=dict(SANDBOX_CONFIG))
