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
    # facts_dedup applies the rules of edgar_core.factrules (ADR-0009), one row per period
    # (cik, taxonomy, tag, unit, period_start, period_end):
    # - occurrences ordered by (filed, accession, val, frame, form, fp, fy): first reported =
    #   earliest, last = latest;
    # - restated only when first and last values differ;
    # - same_filing_conflict when one accession reports the period with different values;
    # - frame / frame_value from the latest occurrence carrying an SEC frame, frame_mismatch when
    #   it disagrees with the last-reported value;
    # - duration_days counted inclusively and duration_class by the ADR-0009 day ranges.
    # tests/unit/test_facts_agreement.py checks that this view and get_fact_series agree.
    """
    CREATE OR REPLACE VIEW facts_dedup AS
    WITH ordered AS (
        SELECT
            f.*,
            row_number() OVER (
                PARTITION BY cik, taxonomy, tag, unit, period_start, period_end
                ORDER BY filed, accession, val, coalesce(frame, ''), coalesce(form, ''),
                         coalesce(fp, ''), coalesce(fy, 0)
            ) AS rn_first,
            row_number() OVER (
                PARTITION BY cik, taxonomy, tag, unit, period_start, period_end
                ORDER BY filed DESC, accession DESC, val DESC, coalesce(frame, '') DESC,
                         coalesce(form, '') DESC, coalesce(fp, '') DESC, coalesce(fy, 0) DESC
            ) AS rn_last,
            count(*) OVER (
                PARTITION BY cik, taxonomy, tag, unit, period_start, period_end
            ) AS occurrences
        FROM facts f
    ),
    per_filing AS (
        SELECT cik, taxonomy, tag, unit, period_start, period_end, accession,
               count(DISTINCT val) AS n_values
        FROM facts
        GROUP BY cik, taxonomy, tag, unit, period_start, period_end, accession
    ),
    conflicts AS (
        SELECT cik, taxonomy, tag, unit, period_start, period_end,
               bool_or(n_values > 1) AS same_filing_conflict
        FROM per_filing
        GROUP BY cik, taxonomy, tag, unit, period_start, period_end
    ),
    framed AS (
        SELECT cik, taxonomy, tag, unit, period_start, period_end, frame, val AS frame_value
        FROM facts
        WHERE frame IS NOT NULL
        QUALIFY row_number() OVER (
            PARTITION BY cik, taxonomy, tag, unit, period_start, period_end
            ORDER BY filed DESC, accession DESC, val DESC, coalesce(frame, '') DESC,
                         coalesce(form, '') DESC, coalesce(fp, '') DESC, coalesce(fy, 0) DESC
        ) = 1
    )
    SELECT
        l.cik, l.taxonomy, l.tag, l.unit, l.period_start, l.period_end,
        CASE WHEN l.period_start IS NULL THEN NULL
             ELSE date_diff('day', l.period_start, l.period_end) + 1 END AS duration_days,
        CASE
            WHEN l.period_start IS NULL THEN 'instant'
            WHEN date_diff('day', l.period_start, l.period_end) + 1 BETWEEN 84 AND 98
                THEN 'quarter'
            WHEN date_diff('day', l.period_start, l.period_end) + 1 BETWEEN 175 AND 189
                THEN 'half_year'
            WHEN date_diff('day', l.period_start, l.period_end) + 1 BETWEEN 266 AND 280
                THEN 'nine_months'
            WHEN date_diff('day', l.period_start, l.period_end) + 1 BETWEEN 357 AND 371
                THEN 'annual'
            ELSE 'other'
        END AS duration_class,
        l.val AS value,
        l.accession, l.form, l.filed, l.fy, l.fp,
        fr.frame, fr.frame_value,
        coalesce(fr.frame_value <> l.val, false) AS frame_mismatch,
        f.val AS first_reported_value,
        f.accession AS first_reported_accession,
        f.filed AS first_reported_filed,
        f.val <> l.val AS restated,
        l.occurrences,
        c.same_filing_conflict,
        l.source_url, l.retrieved_at
    FROM ordered l
    JOIN ordered f
      ON f.rn_first = 1
     AND f.cik = l.cik AND f.taxonomy = l.taxonomy AND f.tag = l.tag AND f.unit = l.unit
     AND f.period_start IS NOT DISTINCT FROM l.period_start AND f.period_end = l.period_end
    JOIN conflicts c
      ON c.cik = l.cik AND c.taxonomy = l.taxonomy AND c.tag = l.tag AND c.unit = l.unit
     AND c.period_start IS NOT DISTINCT FROM l.period_start AND c.period_end = l.period_end
    LEFT JOIN framed fr
      ON fr.cik = l.cik AND fr.taxonomy = l.taxonomy AND fr.tag = l.tag AND fr.unit = l.unit
     AND fr.period_start IS NOT DISTINCT FROM l.period_start AND fr.period_end = l.period_end
    WHERE l.rn_last = 1
    """,
)

TABLES = ("companies", "filings", "facts", "documents")
VIEWS = ("facts_dedup",)


def create_schema(conn: duckdb.DuckDBPyConnection) -> None:
    """Create all ledger tables and views. Safe to run repeatedly."""
    for stmt in DDL:
        conn.execute(stmt)
