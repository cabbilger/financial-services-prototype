"""The agent-facing ledger connection must refuse host file access, network access and writes.

Every refusal here must come from DuckDB's permission layer *before* any I/O: the local-file
case uses a file that really exists, so a refusal cannot be mistaken for "file not found".
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest

from edgar_core.ledger import connect_read_only, init_ledger


@pytest.fixture
def conn(tmp_path: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    path = init_ledger(tmp_path / "ledger.duckdb")
    with connect_read_only(path) as c:
        yield c


@pytest.fixture
def existing_file(tmp_path: Path) -> str:
    p = tmp_path / "secret.csv"
    p.write_text("user,password\nroot,hunter2\n")
    return p.as_posix()


def refused(conn: duckdb.DuckDBPyConnection, sql: str) -> duckdb.Error:
    with pytest.raises(duckdb.Error) as ei:
        conn.execute(sql).fetchall()
    return ei.value


def test_ledger_queries_still_work(conn: duckdb.DuckDBPyConnection) -> None:
    assert conn.execute("SELECT count(*) FROM facts").fetchone() == (0,)
    assert conn.execute("SELECT count(*) FROM facts_dedup").fetchone() == (0,)


@pytest.mark.parametrize(
    "template",
    [
        "SELECT * FROM read_csv('{f}')",
        "SELECT * FROM read_csv_auto('{f}')",
        "SELECT * FROM read_text('{f}')",
        "SELECT * FROM read_blob('{f}')",
        "SELECT * FROM '{f}'",
        "SELECT * FROM glob('{dir}/*')",
    ],
)
def test_existing_host_file_read_refused(
    conn: duckdb.DuckDBPyConnection, existing_file: str, template: str
) -> None:
    sql = template.format(f=existing_file, dir=existing_file.rsplit("/", 1)[0])
    err = refused(conn, sql)
    assert isinstance(err, duckdb.PermissionException), err


@pytest.mark.parametrize("path", ["/etc/passwd", "C:/Windows/win.ini"])
def test_system_file_read_refused(conn: duckdb.DuckDBPyConnection, path: str) -> None:
    assert isinstance(
        refused(conn, f"SELECT * FROM read_csv('{path}')"), duckdb.PermissionException
    )


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/data.csv",
        "http://169.254.169.254/latest/meta-data/",
        "s3://bucket/key.parquet",
    ],
)
def test_remote_reads_refused(conn: duckdb.DuckDBPyConnection, url: str) -> None:
    for fn in ("read_csv", "read_parquet", "read_json"):
        assert isinstance(refused(conn, f"SELECT * FROM {fn}('{url}')"), duckdb.PermissionException)


def test_file_writes_refused(conn: duckdb.DuckDBPyConnection, tmp_path: Path) -> None:
    out = (tmp_path / "exfil.csv").as_posix()
    refused(conn, f"COPY (SELECT 1) TO '{out}'")
    assert not (tmp_path / "exfil.csv").exists()


def test_attach_refused(conn: duckdb.DuckDBPyConnection, tmp_path: Path) -> None:
    other = init_ledger(tmp_path / "other.duckdb").as_posix()
    assert isinstance(refused(conn, f"ATTACH '{other}' AS o"), duckdb.PermissionException)


@pytest.mark.parametrize("sql", ["INSTALL httpfs", "LOAD httpfs", "INSTALL spatial FROM community"])
def test_extensions_refused(conn: duckdb.DuckDBPyConnection, sql: str) -> None:
    refused(conn, sql)


@pytest.mark.parametrize(
    "sql",
    [
        "SET enable_external_access = true",
        "SET autoinstall_known_extensions = true",
        "SET lock_configuration = false",
        "RESET enable_external_access",
    ],
)
def test_configuration_locked(conn: duckdb.DuckDBPyConnection, sql: str) -> None:
    refused(conn, sql)


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO companies VALUES ('0000000001','x',[],[],NULL,NULL,NULL,NULL,'u',now())",
        "DELETE FROM facts",
        "DROP TABLE facts",
        "CREATE TABLE t (a INT)",
    ],
)
def test_database_writes_refused(conn: duckdb.DuckDBPyConnection, sql: str) -> None:
    refused(conn, sql)
