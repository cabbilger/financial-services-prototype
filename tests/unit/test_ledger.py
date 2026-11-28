from pathlib import Path

import duckdb
import pytest

from edgar_core.ledger import (
    TABLES,
    VIEWS,
    LedgerNotFound,
    connect_read_only,
    create_schema,
    init_ledger,
)

PROV = "'https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json', TIMESTAMPTZ '2026-01-01'"


def names(conn: duckdb.DuckDBPyConnection, kind: str) -> set[str]:
    rows = conn.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_type = ?", [kind]
    ).fetchall()
    return {str(r[0]) for r in rows}


def test_schema_created_and_idempotent() -> None:
    conn = duckdb.connect()
    create_schema(conn)
    create_schema(conn)
    assert names(conn, "BASE TABLE") == set(TABLES)
    assert names(conn, "VIEW") == set(VIEWS)


def test_facts_have_provenance_columns() -> None:
    conn = duckdb.connect()
    create_schema(conn)
    cols = {str(r[0]) for r in conn.execute("DESCRIBE facts").fetchall()}
    assert {
        "cik",
        "taxonomy",
        "tag",
        "unit",
        "period_start",
        "period_end",
        "val",
        "accession",
        "fy",
        "fp",
        "form",
        "filed",
        "frame",
        "source_url",
        "retrieved_at",
    } <= cols


def test_facts_dedup_placeholder_keeps_latest_filed() -> None:
    conn = duckdb.connect()
    create_schema(conn)
    insert = (
        "INSERT INTO facts (cik, taxonomy, tag, unit, period_start, period_end, val, accession, "
        "fy, fp, form, filed, frame, source_url, retrieved_at) VALUES "
    )
    conn.execute(
        insert
        + "('0000320193','us-gaap','Revenues','USD','2023-01-01','2023-12-31',100,"
        + f"'0000320193-24-000001',2023,'FY','10-K','2024-02-01','CY2023',{PROV}),"
        + "('0000320193','us-gaap','Revenues','USD','2023-01-01','2023-12-31',105,"
        + f"'0000320193-25-000001',2024,'FY','10-K','2025-02-01',NULL,{PROV})"
    )
    assert conn.execute("SELECT count(*) FROM facts").fetchone() == (2,)
    assert conn.execute("SELECT val, accession FROM facts_dedup").fetchall() == [
        (105, "0000320193-25-000001")
    ]


def test_init_and_read_only_connection(tmp_path: Path) -> None:
    path = init_ledger(tmp_path / "sub" / "ledger.duckdb")
    init_ledger(path)  # idempotent on an existing file
    with connect_read_only(path) as conn:
        assert names(conn, "BASE TABLE") == set(TABLES)
        with pytest.raises(duckdb.Error):
            conn.execute("CREATE TABLE x (a INT)")
        with pytest.raises(duckdb.Error):
            conn.execute("DELETE FROM facts")


def test_read_only_missing_ledger(tmp_path: Path) -> None:
    with pytest.raises(LedgerNotFound, match="ledger init"):
        connect_read_only(tmp_path / "nope.duckdb")
