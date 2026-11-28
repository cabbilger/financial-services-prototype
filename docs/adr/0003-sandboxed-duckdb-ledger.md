# ADR-0003: Sandboxed DuckDB for agent SQL

- Status: Accepted
- Date: 2026-11-28
- Deciders: maintainer

## Context
`query_ledger` will run model-written SQL. DuckDB's `read_only=True` protects only the database
file. A probe showed that without further settings, SQL could still read host files, write files
with `COPY … TO`, install extensions and attempt HTTP requests. Threat model T4.

## Decision
The agent-facing connection (`connect_read_only`) sets:
- `read_only=True`
- `enable_external_access=false`
- extension autoload, autoinstall and community extensions off
- `lock_configuration=true`

`query_ledger` must use only this connection. Writes to the ledger happen only through
operator-run CLI commands.

## Consequences
The agent can't load CSV or Parquet files. Data must be loaded into the ledger first, by an
operator command.

## Verification
`tests/unit/test_ledger_sandbox.py`.
