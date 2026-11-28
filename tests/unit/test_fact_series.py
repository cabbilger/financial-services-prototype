"""get_fact_series against recorded company-concept and submissions fixtures.

Expected numbers are computed from the raw fixture JSON inside each test, independently of the
code under test.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from edgar_core.factrules import classify
from edgar_core.provenance import NotFound, Result
from edgar_core.tools import ToolContext
from edgar_core.tools.facts import FactPoint, GetFactSeriesOutput, concept_unit, get_fact_series
from tests.unit.conftest import FIXTURES, Harness, recorded_handler

APPLE, REPLIGEN, AXON, ADM = "0000320193", "0000730272", "0001069183", "0000007084"
EXCL = "RevenueFromContractWithCustomerExcludingAssessedTax"
INCL = "RevenueFromContractWithCustomerIncludingAssessedTax"


def run(
    harness: Harness,
    cik: str,
    item: str,
    unit: str = "USD",
    pt: str = "duration",
    q4: bool = False,
) -> Result[GetFactSeriesOutput] | NotFound:
    ctx = ToolContext(client=harness.client(recorded_handler()))
    return get_fact_series(cik, item, unit, pt, q4, ctx=ctx)  # pyright: ignore[reportArgumentType]


def ok(harness: Harness, cik: str, item: str, **kw: Any) -> GetFactSeriesOutput:
    r = run(harness, cik, item, **kw)
    assert isinstance(r, Result), r
    return r.value


def raw(cik: str, tag: str, unit: str = "USD") -> list[dict[str, Any]]:
    data = json.loads((FIXTURES / f"companyconcept_CIK{cik}_{tag}.json").read_bytes())
    return data["units"][unit]


def raw_period(cik: str, tag: str, start: str | None, end: str) -> list[dict[str, Any]]:
    return sorted(
        (f for f in raw(cik, tag) if f.get("start") == start and f["end"] == end),
        key=lambda f: (f["filed"], f["accn"], f["val"]),
    )


def point(out: GetFactSeriesOutput, start: date | None, end: date) -> FactPoint:
    return next(p for p in out.points if (p.period_start, p.period_end) == (start, end))


# --- restatements: first / last reported ------------------------------------------------------


def test_repligen_fy2023_revenue_restated(harness: Harness) -> None:
    p = point(ok(harness, REPLIGEN, "revenue"), date(2023, 1, 1), date(2023, 12, 31))
    occ = raw_period(REPLIGEN, INCL, "2023-01-01", "2023-12-31")
    assert p.tag == INCL  # the Excluding-tax tag is a recorded 404; Including is next
    assert p.first_reported_value == Decimal(occ[0]["val"])
    assert p.first_reported_accession == occ[0]["accn"] == "0000950170-24-018809"
    assert (p.value, p.accession) == (Decimal(occ[-1]["val"]), occ[-1]["accn"])
    assert p.restated
    assert p.occurrences == len(occ)
    assert p.duration_class == "annual"


def test_axon_fy2024_current_liabilities_restated(harness: Harness) -> None:
    out = ok(harness, AXON, "us-gaap:LiabilitiesCurrent", pt="instant")
    p = point(out, None, date(2024, 12, 31))
    occ = raw_period(AXON, "LiabilitiesCurrent", None, "2024-12-31")
    assert p.duration_class == "instant"
    assert p.first_reported_accession == occ[0]["accn"] == "0001069183-25-000019"
    assert p.first_reported_value == Decimal(occ[0]["val"])
    assert (p.value, p.accession) == (Decimal(occ[-1]["val"]), occ[-1]["accn"])
    assert p.restated


def test_adm_10ka_changed_no_revenue_values(harness: Harness) -> None:
    p = point(ok(harness, ADM, "revenue"), date(2023, 1, 1), date(2023, 12, 31))
    assert not p.restated


# --- revenue tag selection and conflicts --------------------------------------------------------


def test_adm_tag_conflict_flagged_not_silently_picked(harness: Harness) -> None:
    p = point(ok(harness, ADM, "revenue"), date(2022, 1, 1), date(2022, 12, 31))
    assert p.tag == EXCL  # first candidate in ADR-0008 order
    assert p.tag_conflict
    assert p.alternatives == {EXCL: Decimal(27606000000), "Revenues": Decimal(101556000000)}
    assert any("tag conflict" in w for w in p.warnings)


def test_repligen_overlapping_tags_agree_no_conflict(harness: Harness) -> None:
    both = [p for p in ok(harness, REPLIGEN, "revenue").points if len(p.alternatives) > 1]
    assert len(both) == 9
    assert not any(p.tag_conflict for p in both)
    assert all(p.tag == INCL for p in both)  # Including-tax outranks Revenues


def test_axon_tag_switch_recorded_per_point(harness: Harness) -> None:
    out = ok(harness, AXON, "revenue")
    assert out.tags_found == [EXCL, "SalesRevenueNet"]
    tags_by_year = {p.period_end.year: p.tag for p in out.points if p.duration_class == "annual"}
    assert tags_by_year[2010] == "SalesRevenueNet"
    assert tags_by_year[2024] == EXCL


def test_apple_uses_all_three_tags_it_reported(harness: Harness) -> None:
    out = ok(harness, APPLE, "revenue")
    assert out.tags_found == [EXCL, "Revenues", "SalesRevenueNet"]
    assert out.sic == "3571"
    latest = max(
        (p for p in out.points if p.duration_class == "annual"), key=lambda p: p.period_end
    )
    assert (latest.period_start, latest.period_end) == (date(2025, 9, 28), date(2026, 9, 26))
    assert latest.tag == EXCL
    assert latest.accession == "0000320193-26-000026"  # FY2026 10-K


@pytest.mark.parametrize(
    ("cik", "sic", "kind"), [("726601", "6022", "bank"), ("1681206", "6331", "insurer")]
)
def test_revenue_not_found_for_banks_and_insurers(
    harness: Harness, cik: str, sic: str, kind: str
) -> None:
    r = run(harness, cik, "revenue")
    assert isinstance(r, NotFound)
    assert f"SIC {sic}" in r.reason
    assert kind in r.reason
    assert not any("companyconcept" in str(q.url) for q in harness.requests)


def test_explicit_tag_bypasses_sic_rule(harness: Harness) -> None:
    """The bank/insurer rule applies to the generic 'revenue' item only."""
    r = run(harness, "726601", "us-gaap:Revenues")
    assert isinstance(r, NotFound)
    assert "SIC" not in r.reason  # not recorded -> 404 -> "no facts", not the SIC rule


# --- durations ------------------------------------------------------------------------------


def test_classification_by_days_not_fp(harness: Harness) -> None:
    out = ok(harness, APPLE, "revenue")
    for p in out.points:
        assert p.duration_class == classify(p.period_start, p.period_end)
    # 10-Q facts carry fp=Q3 for both the three-month and the nine-month column.
    q3 = {(f["start"], f["end"]) for f in raw(APPLE, EXCL) if f["fp"] == "Q3"}
    classes = {
        point(out, date.fromisoformat(s), date.fromisoformat(e)).duration_class for s, e in q3
    }
    assert {"quarter", "nine_months"} <= classes


def test_duration_and_instant_never_mixed(harness: Harness) -> None:
    assert all(p.period_start is not None for p in ok(harness, APPLE, "revenue").points)
    assets = ok(harness, APPLE, "us-gaap:Assets", pt="instant")
    assert all(p.duration_class == "instant" for p in assets.points)
    r = run(harness, APPLE, "us-gaap:Assets", pt="duration")
    assert isinstance(r, NotFound)


# --- derived Q4 ------------------------------------------------------------------------------


def test_apple_fy2026_q4_derived_from_nine_months(harness: Harness) -> None:
    out = ok(harness, APPLE, "revenue", q4=True)
    q4 = next(p for p in out.derived_q4 if p.period_end == date(2026, 9, 26))
    annual = raw_period(APPLE, EXCL, "2025-09-28", "2026-09-26")[-1]
    nine = [
        f
        for f in raw(APPLE, EXCL)
        if f["start"] == "2025-09-28"
        and classify(date.fromisoformat(f["start"]), date.fromisoformat(f["end"])) == "nine_months"
    ]
    nine_last = sorted(nine, key=lambda f: (f["filed"], f["accn"], f["val"]))[-1]
    assert q4.derived
    assert q4.derivation is not None
    assert q4.derivation.startswith("annual minus nine-month")
    assert q4.value == Decimal(annual["val"]) - Decimal(nine_last["val"])
    assert q4.period_start == date.fromisoformat(nine_last["end"]).replace() + (
        date(2000, 1, 2) - date(2000, 1, 1)
    )
    assert q4.duration_class == "quarter"
    assert [c.accession for c in q4.components] == [annual["accn"], nine_last["accn"]]
    assert q4.accession is None


def test_q4_fallback_to_three_quarters_on_real_data(harness: Harness) -> None:
    """Apple's `Revenues` tag has annual and quarterly periods but no nine-month ones."""
    out = ok(harness, APPLE, "us-gaap:Revenues", q4=True)
    assert out.derived_q4
    assert all(p.derivation and "Q1, Q2 and Q3" in p.derivation for p in out.derived_q4)


def test_q4_gaps_are_reported(harness: Harness) -> None:
    out = ok(harness, APPLE, "revenue", q4=True)
    annual = [p for p in out.points if p.duration_class == "annual"]
    assert len(out.derived_q4) + len(out.q4_gaps) == len(annual)
    assert all("align" in g.reason or "quarter" in g.reason for g in out.q4_gaps)


def test_eps_never_derived(harness: Harness) -> None:
    r = run(harness, APPLE, "us-gaap:EarningsPerShareBasic", unit="USD/shares", q4=True)
    assert isinstance(r, NotFound)
    assert "Per-share" in r.reason
    assert harness.requests == []  # refused before any request


def test_instant_never_derived(harness: Harness) -> None:
    r = run(harness, APPLE, "us-gaap:Assets", pt="instant", q4=True)
    assert isinstance(r, NotFound)
    assert "duration items only" in r.reason


def test_q4_gaps_name_their_tag_and_period(harness: Harness) -> None:
    """Apple's `Revenues` tag has one annual period without aligned quarters; it is listed as a
    gap with its tag and dates, next to the years that could be derived."""
    out = ok(harness, APPLE, "us-gaap:Revenues", q4=True)
    assert out.q4_gaps
    assert all(g.tag == "Revenues" for g in out.q4_gaps)
    assert all(g.annual_start < g.annual_end for g in out.q4_gaps)


def test_no_derivable_q4_at_all_is_not_found(harness: Harness) -> None:
    """Burtech (companyfacts only, no companyconcept fixtures): an unrecorded tag is a 404,
    so asking for Q4 returns NotFound rather than an empty success."""
    r = run(harness, "2098707", "us-gaap:Revenues", q4=True)
    assert isinstance(r, NotFound)


# --- units, inputs, provenance --------------------------------------------------------------


@pytest.mark.parametrize("unit", ["USD/shares", "USD-per-shares"])
def test_eps_series_either_unit_spelling(harness: Harness, unit: str) -> None:
    out = ok(harness, APPLE, "us-gaap:EarningsPerShareBasic", unit=unit)
    assert out.unit == "USD/shares"
    assert out.points


def test_concept_unit() -> None:
    assert concept_unit("USD-per-shares") == "USD/shares"
    assert concept_unit("USD") == "USD"


def test_wrong_unit_is_not_found_and_lists_units(harness: Harness) -> None:
    r = run(harness, APPLE, "revenue", unit="shares")
    assert isinstance(r, NotFound)
    assert "units reported" in r.reason
    assert "USD" in r.reason


def test_unused_tag_is_not_found(harness: Harness) -> None:
    r = run(harness, APPLE, "us-gaap:NoSuchTagXyz")
    assert isinstance(r, NotFound)


def test_provenance_per_point(harness: Harness) -> None:
    r = run(harness, REPLIGEN, "revenue")
    assert isinstance(r, Result)
    assert len(r.provenance) == len(r.value.points)
    for prov, p in zip(r.provenance, r.value.points, strict=True):
        assert (prov.tag, prov.unit, prov.accession) == (p.tag, "USD", p.accession)
        assert (prov.period_start, prov.period_end, prov.frame) == (
            p.period_start,
            p.period_end,
            p.frame,
        )
        assert prov.url.endswith(f"/us-gaap/{p.tag}.json")


def test_derived_points_carry_component_provenance(harness: Harness) -> None:
    r = run(harness, APPLE, "revenue", q4=True)
    assert isinstance(r, Result)
    extra = r.provenance[len(r.value.points) :]
    assert len(extra) == sum(len(p.components) for p in r.value.derived_q4)


def test_works_offline_after_one_run(harness: Harness) -> None:
    ok(harness, REPLIGEN, "revenue")
    offline = harness.client(recorded_handler(), offline=True, user_agent=None)
    r = get_fact_series(REPLIGEN, "revenue", "USD", "duration", ctx=ToolContext(client=offline))
    assert isinstance(r, Result)


def test_selected_provenance_does_not_inherit_other_filing_frame() -> None:
    from dataclasses import replace
    from datetime import UTC, datetime
    from decimal import Decimal

    from edgar_core.factrules import Occurrence, dedup
    from edgar_core.tools.facts import _point, _prov  # pyright: ignore[reportPrivateUsage]

    older = Occurrence(
        "us-gaap",
        "Revenues",
        "USD",
        date(2023, 1, 1),
        date(2023, 12, 31),
        Decimal(100),
        "0000000001-24-000001",
        2023,
        "FY",
        "10-K",
        date(2024, 2, 1),
        "CY2023",
        "https://data.sec.gov/example",
        datetime(2026, 1, 1, tzinfo=UTC),
    )
    newer = replace(
        older, val=Decimal(110), accn="0000000001-25-000001", filed=date(2025, 2, 1), frame=None
    )
    [period] = dedup([older, newer])
    point = _point(period, {}, False)
    provenance = _prov("0000000001", period.last, point.frame)
    assert (point.accession, point.frame, provenance.accession, provenance.frame) == (
        newer.accn,
        None,
        newer.accn,
        None,
    )
    assert (
        point.frame_evidence_accession,
        point.frame_evidence_frame,
        point.frame_evidence_value,
    ) == (older.accn, "CY2023", Decimal(100))


def test_axon_occurrences_include_amendment(harness: Harness) -> None:
    series = ok(harness, AXON, "us-gaap:LiabilitiesCurrent", pt="instant")
    p = point(series, None, date(2024, 12, 31))
    observed = {(o.value, o.accession) for o in p.reported_occurrences}
    assert (Decimal("997586000"), "0001069183-25-000019") in observed
    assert (Decimal("1677875000"), "0001069183-25-000075") in observed
    assert (Decimal("1677875000"), "0001628280-26-011360") in observed
