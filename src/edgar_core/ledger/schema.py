"""DuckDB ledger schema (Phase 1A: schema only, no loaders).

Migration-free: every statement is `CREATE ... IF NOT EXISTS` / `CREATE OR REPLACE VIEW`, so
`create_schema` is idempotent. Every row carries its provenance (`source_url`, `retrieved_at`).

Conventions:
- `cik` is the 10-digit zero-padded string; `accession` is the dashed form.
- `facts` holds one row per fact *occurrence*: the same economic fact reported in several filings
  (comparatives, amendments) appears once per filing. De-duplication happens in `facts_dedup`.
"""

from __future__ import annotations

import duckdb

DDL: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS companies (
        cik              VARCHAR PRIMARY KEY,   -- 10-digit, zero-padded
        name             VARCHAR NOT NULL,
        tickers          VARCHAR[],
        exchanges        VARCHAR[],
        sic              VARCHAR,
        sic_description  VARCHAR,
        fiscal_year_end  VARCHAR,               -- MMDD as reported in submissions
        state_of_incorporation VARCHAR,
        source_url       VARCHAR NOT NULL,
        retrieved_at     TIMESTAMPTZ NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS filings (
        accession            VARCHAR PRIMARY KEY,   -- dashed ##########-##-######
        cik                  VARCHAR NOT NULL,
        form                 VARCHAR NOT NULL,
        filing_date          DATE,
        report_date          DATE,
        acceptance_datetime  TIMESTAMPTZ,
        act                  VARCHAR,
        file_number          VARCHAR,
        items                VARCHAR,               -- 8-K item list as reported
        primary_document     VARCHAR,
        primary_doc_description VARCHAR,
        is_xbrl              BOOLEAN,
        is_inline_xbrl       BOOLEAN,
        size_bytes           BIGINT,
        source_url           VARCHAR NOT NULL,      -- submissions file the row came from
        retrieved_at         TIMESTAMPTZ NOT NULL
    )
    """,
    """
    CREATE SEQUENCE IF NOT EXISTS facts_id_seq START 1
    """,
    """
    CREATE TABLE IF NOT EXISTS facts (
        fact_id       BIGINT PRIMARY KEY DEFAULT nextval('facts_id_seq'),
        cik           VARCHAR NOT NULL,
        taxonomy      VARCHAR NOT NULL,     -- us-gaap, dei, ifrs-full, srt, or company prefix
        tag           VARCHAR NOT NULL,
        unit          VARCHAR NOT NULL,     -- USD, shares, USD/shares, pure, ...
        period_start  DATE,                 -- NULL for instant facts
        period_end    DATE NOT NULL,
        val           DECIMAL(38, 10) NOT NULL,
        accession     VARCHAR NOT NULL,     -- filing that reported this occurrence
        fy            INTEGER,              -- describes the FILING, not the fact period
        fp            VARCHAR,              -- describes the FILING, not the fact period
        form          VARCHAR,
        filed         DATE NOT NULL,
        frame         VARCHAR,              -- calendar-aligned frame, when SEC assigned one
        source_url    VARCHAR NOT NULL,     -- companyfacts / companyconcept URL
        retrieved_at  TIMESTAMPTZ NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS documents (
        url           VARCHAR PRIMARY KEY,
        cik           VARCHAR NOT NULL,
        accession     VARCHAR NOT NULL,
        file_name     VARCHAR NOT NULL,
        doc_type      VARCHAR,              -- e.g. 10-K, EX-99.1
        description   VARCHAR,
        content_type  VARCHAR,
        size_bytes    BIGINT,
        sha256        VARCHAR,
        retrieved_at  TIMESTAMPTZ NOT NULL
    )
    """,
    # PLACEHOLDER — to be finalized in Phase 1B together with get_fact_series.
    # Current rule: one row per (cik, taxonomy, tag, unit, period_start, period_end), keeping the
    # latest-filed occurrence. Open items: first-reported vs last-reported columns, amendment
    # handling, tie-breaks for same-day filings, and duration/instant separation.
    """
    CREATE OR REPLACE VIEW facts_dedup AS
    SELECT *
    FROM facts
    QUALIFY row_number() OVER (
        PARTITION BY cik, taxonomy, tag, unit, period_start, period_end
        ORDER BY filed DESC, accession DESC
    ) = 1
    """,
)

TABLES = ("companies", "filings", "facts", "documents")
VIEWS = ("facts_dedup",)


def create_schema(conn: duckdb.DuckDBPyConnection) -> None:
    """Create all ledger tables and views. Safe to run repeatedly."""
    for stmt in DDL:
        conn.execute(stmt)
