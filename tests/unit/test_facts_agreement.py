"""The ledger view `facts_dedup` and `get_fact_series` must agree on every fixture.

For each recorded company-concept fixture (each unit, both period types), the occurrences are
loaded into an in-memory ledger and the view's rows are compared, field by field, with the
points `get_fact_series` returns for the same explicit tag. The companyfacts fixture and a
synthetic set of edge cases (conflicts the real data doesn't contain) are compared with
`factrules.dedup` directly, which is what `get_fact_series` uses.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb
import pytest

from edgar_core.factrules import Occurrence, PeriodFacts, dedup
from edgar_core.ledger import create_schema
from edgar_core.provenance import Result
from edgar_core.tools import ToolContext
from edgar_core.tools.facts import FactPoint, get_fact_series
from tests.unit.conftest import FIXTURES, Harness, recorded_handler

T = datetime(2026, 1, 1, tzinfo=UTC)
COLUMNS = (
    "period_start, period_end, duration_days, duration_class, value, accession, form, filed, "
    "frame, frame_mismatch, first_reported_value, first_reported_accession, "
    "first_reported_filed, restated, occurrences, same_filing_conflict"
)


def concept_fixtures() -> list[Path]:
    return sorted(
        p
        for p in FIXTURES.glob("companyconcept_*.json")
        if not p.name.endswith(".meta.json") and p.stat().st_size > 0
    )


def occurrences_from(data: dict[str, Any], taxonomy: str, tag: str) -> list[Occurrence]:
    out: list[Occurrence] = []
    for unit, facts in data["units"].items():
        for f in facts:
            out.append(
                Occurrence(
                    taxonomy,
                    tag,
                    unit,
                    date.fromisoformat(f["start"]) if "start" in f else None,
                    date.fromisoformat(f["end"]),
                    Decimal(str(f["val"])),
                    f["accn"],
                    f.get("fy"),
                    f.get("fp"),
                    f.get("form"),
                    date.fromisoformat(f["filed"]),
                    f.get("frame"),
                    "https://data.sec.gov/x",
                    T,
                )
            )
    return out


def load(occs: list[Occurrence], cik: str = "0000000001") -> duckdb.DuckDBPyConnection:
    conn = duckdb.connect()
    create_schema(conn)
    conn.executemany(
        "INSERT INTO facts (cik, taxonomy, tag, unit, period_start, period_end, val, accession, "
        "fy, fp, form, filed, frame, source_url, retrieved_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                cik,
                o.taxonomy,
                o.tag,
                o.unit,
                o.start,
                o.end,
                o.val,
                o.accn,
                o.fy,
                o.fp,
                o.form,
                o.filed,
                o.frame,
                o.source_url,
                o.retrieved_at,
            )
            for o in occs
        ],
    )
    return conn


def view_rows(
    conn: duckdb.DuckDBPyConnection, tag: str, unit: str, instant: bool | None = None
) -> list[tuple[Any, ...]]:
    where = "tag = ? AND unit = ?"
    if instant is not None:
        where += " AND period_start IS " + ("NULL" if instant else "NOT NULL")
    return conn.execute(
        f"SELECT {COLUMNS} FROM facts_dedup WHERE {where} "
        "ORDER BY period_end, coalesce(period_start, period_end)",
        [tag, unit],
    ).fetchall()


def from_rules(p: PeriodFacts) -> tuple[Any, ...]:
    framed = p.framed
    return (
        p.start,
        p.end,
        p.duration_days,
        p.duration_class,
        p.last.val,
        p.last.accn,
        p.last.form,
        p.last.filed,
        framed.frame if framed else None,
        p.frame_mismatch,
        p.first.val,
        p.first.accn,
        p.first.filed,
        p.restated,
        len(p.occurrences),
        bool(p.same_filing_conflicts),
    )


def from_point(p: FactPoint, frame_mismatch: bool) -> tuple[Any, ...]:
    return (
        p.period_start,
        p.period_end,
        p.duration_days,
        p.duration_class,
        p.value,
        p.accession,
        p.form,
        p.filed,
        p.frame,
        frame_mismatch,
        p.first_reported_value,
        p.first_reported_accession,
        p.first_reported_filed,
        p.restated,
        p.occurrences,
        p.same_filing_conflict,
    )


def normalize(rows: list[tuple[Any, ...]]) -> list[tuple[Any, ...]]:
    """DuckDB returns DECIMAL(38,10) values; compare numerically."""
    return [tuple(Decimal(v) if isinstance(v, Decimal) else v for v in r) for r in rows]


CASES = [
    (p, unit, pt)
    for p in concept_fixtures()
    for unit, facts in json.loads(p.read_bytes())["units"].items()
    for pt in ("duration", "instant")
    if any(("start" in f) == (pt == "duration") for f in facts)
]


@pytest.mark.parametrize(
    ("path", "unit", "period_type"),
    CASES,
    ids=[f"{p.name[15:60]}-{u}-{t}" for p, u, t in CASES],
)
def test_view_agrees_with_get_fact_series(
    harness: Harness, path: Path, unit: str, period_type: str
) -> None:
    data = json.loads(path.read_bytes())
    cik = f"{data['cik']:010d}"
    occs = occurrences_from(data, data["taxonomy"], data["tag"])
    conn = load(occs, cik)

    r = get_fact_series(
        cik,
        f"{data['taxonomy']}:{data['tag']}",
        unit,
        period_type,  # pyright: ignore[reportArgumentType]
        ctx=ToolContext(client=harness.client(recorded_handler())),
    )
    assert isinstance(r, Result), r
    mismatch = {
        (p.period_start, p.period_end): any("frame check" in w for w in p.warnings)
        for p in r.value.points
    }
    series = [from_point(p, mismatch[(p.period_start, p.period_end)]) for p in r.value.points]
    view = normalize(view_rows(conn, data["tag"], unit, instant=period_type == "instant"))
    assert len(view) == len(series) > 0
    assert view == series


def test_view_agrees_with_rules_on_companyfacts() -> None:
    data = json.loads((FIXTURES / "companyfacts_CIK0002098707.json").read_bytes())
    occs = [
        o
        for tax, tags in data["facts"].items()
        for tag, concept in tags.items()
        for o in occurrences_from(concept, tax, tag)
    ]
    conn = load(occs)
    checked = 0
    for tax, tags in data["facts"].items():
        for tag, concept in tags.items():
            for unit in concept["units"]:
                rules = [
                    from_rules(p)
                    for p in dedup(
                        o for o in occs if (o.taxonomy, o.tag, o.unit) == (tax, tag, unit)
                    )
                ]
                assert normalize(view_rows(conn, tag, unit)) == rules, (tax, tag, unit)
                checked += len(rules)
    assert checked > 50


def test_view_agrees_with_rules_on_edge_cases() -> None:
    """Synthetic: same-filing conflict, frame disagreement, same-day filings, restatement,
    instant, an 'other'-length duration, and equal ordering keys differing only in frame."""
    fy = (date(2023, 1, 1), date(2023, 12, 31))

    def o(
        start: date | None, end: date, val: int, accn: str, filed: date, frame: str | None = None
    ) -> Occurrence:
        return Occurrence(
            "us-gaap",
            "X",
            "USD",
            start,
            end,
            Decimal(val),
            accn,
            2023,
            "FY",
            "10-K",
            filed,
            frame,
            "https://data.sec.gov/x",
            T,
        )

    occs = [
        o(*fy, 10, "0000000001-24-000001", date(2024, 2, 1)),
        o(*fy, 11, "0000000001-24-000001", date(2024, 2, 1)),  # same-filing conflict
        o(
            date(2022, 1, 1),
            date(2022, 12, 31),
            5,
            "0000000001-23-000001",
            date(2023, 2, 1),
            "CY2022",
        ),
        o(
            date(2022, 1, 1), date(2022, 12, 31), 6, "0000000001-24-000001", date(2024, 2, 1)
        ),  # frame disagrees
        o(None, date(2023, 12, 31), 7, "0000000001-24-000001", date(2024, 2, 1)),
        o(None, date(2023, 12, 31), 8, "0000000001-24-000002", date(2024, 2, 1)),  # same day
        o(
            date(2023, 1, 1), date(2023, 8, 31), 3, "0000000001-23-000009", date(2023, 10, 1)
        ),  # other
        o(
            date(2021, 1, 1),
            date(2021, 12, 31),
            4,
            "0000000001-22-000001",
            date(2022, 2, 1),
            "CY2021",
        ),
        o(date(2021, 1, 1), date(2021, 12, 31), 4, "0000000001-22-000001", date(2022, 2, 1)),  # tie
    ]
    conn = load(occs)
    rules = [from_rules(p) for p in dedup(occs)]
    assert normalize(view_rows(conn, "X", "USD")) == rules
    by_class = {r[3] for r in rules}
    assert {"annual", "instant", "other"} <= by_class
    assert any(r[9] for r in rules)  # a frame mismatch is present
    assert any(r[15] for r in rules)  # a same-filing conflict is present
