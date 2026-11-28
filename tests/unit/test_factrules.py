"""Fact rules (edgar_core.factrules): boundaries, invariants and edge cases.

Cases marked synthetic construct occurrences directly, because the recorded fixtures contain
no same-filing conflicts or frame disagreements. Real-data behavior is in test_fact_series.py.
"""

from __future__ import annotations

import random
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from edgar_core.factrules import (
    DerivedQ4,
    Occurrence,
    Q4Gap,
    classify,
    dedup,
    derive_q4,
    duration_days,
    is_per_share_unit,
)

T = datetime(2026, 1, 1, tzinfo=UTC)


def occ(
    start: date | None,
    end: date,
    val: int | str,
    accn: str = "0000000001-24-000001",
    filed: date = date(2024, 2, 1),
    *,
    tag: str = "Revenues",
    unit: str = "USD",
    frame: str | None = None,
    fp: str | None = None,
) -> Occurrence:
    return Occurrence(
        "us-gaap",
        tag,
        unit,
        start,
        end,
        Decimal(val),
        accn,
        None,
        fp,
        "10-K",
        filed,
        frame,
        "https://data.sec.gov/x",
        T,
    )


# --- duration classes ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("days", "cls"),
    [
        (1, "other"),
        (83, "other"),
        (84, "quarter"),
        (98, "quarter"),
        (99, "other"),
        (174, "other"),
        (175, "half_year"),
        (189, "half_year"),
        (190, "other"),
        (265, "other"),
        (266, "nine_months"),
        (280, "nine_months"),
        (281, "other"),
        (356, "other"),
        (357, "annual"),
        (371, "annual"),
        (372, "other"),
        (730, "other"),
    ],
)
def test_duration_boundaries(days: int, cls: str) -> None:
    start = date(2024, 1, 1)
    end = start + timedelta(days=days - 1)
    assert duration_days(start, end) == days
    assert classify(start, end) == cls


def test_instant() -> None:
    assert classify(None, date(2024, 12, 31)) == "instant"


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (date(2023, 1, 1), date(2023, 12, 31)),  # calendar year, 365 days
        (date(2024, 1, 1), date(2024, 12, 31)),  # leap year, 366
        (date(2024, 9, 29), date(2025, 9, 27)),  # Apple 52-week year, 364
        (date(2022, 9, 25), date(2023, 9, 30)),  # Apple 53-week year, 371
    ],
)
def test_annual_includes_52_53_week_years(start: date, end: date) -> None:
    assert classify(start, end) == "annual"


def test_fp_is_never_used_for_classification() -> None:
    q = occ(date(2024, 4, 1), date(2024, 6, 30), 1, fp="FY")  # fp says FY; length says quarter
    assert dedup([q])[0].duration_class == "quarter"


@pytest.mark.parametrize(
    ("unit", "per_share"),
    [
        ("USD/shares", True),
        ("EUR/shares", True),
        ("USD", False),
        ("shares", False),
        ("pure", False),
        ("USD/USD", False),
    ],
)
def test_per_share_units(unit: str, per_share: bool) -> None:
    assert is_per_share_unit(unit) is per_share


# --- first / last reported, restated --------------------------------------------------------

FY23 = (date(2023, 1, 1), date(2023, 12, 31))


def test_first_last_and_restated() -> None:
    a = occ(*FY23, 638, "0000000001-24-000001", date(2024, 2, 22))
    b = occ(*FY23, 632, "0000000001-24-000002", date(2024, 11, 18))
    c = occ(*FY23, 632, "0000000001-25-000001", date(2025, 3, 14))
    [p] = dedup([c, a, b])
    assert (p.first.val, p.first.accn) == (Decimal(638), a.accn)
    assert (p.last.val, p.last.accn) == (Decimal(632), c.accn)
    assert p.restated
    assert len(p.occurrences) == 3


def test_not_restated_when_values_agree() -> None:
    [p] = dedup(
        [
            occ(*FY23, 5, "0000000001-24-000001"),
            occ(*FY23, 5, "0000000001-25-000001", date(2025, 2, 1)),
        ]
    )
    assert not p.restated


def test_restated_compares_first_and_last_only() -> None:
    """A changed-then-reverted value is not 'restated' (first == last); history keeps all."""
    vals = [(5, date(2024, 2, 1)), (6, date(2024, 5, 1)), (5, date(2025, 2, 1))]
    [p] = dedup(occ(*FY23, v, f"0000000001-2{i}-000001", d) for i, (v, d) in enumerate(vals))
    assert not p.restated
    assert {o.val for o in p.occurrences} == {Decimal(5), Decimal(6)}


# --- conflicts (synthetic) -------------------------------------------------------------------


def test_same_filing_conflict_flagged() -> None:
    [p] = dedup([occ(*FY23, 10, "0000000001-24-000009"), occ(*FY23, 11, "0000000001-24-000009")])
    assert p.same_filing_conflicts == {"0000000001-24-000009": (Decimal(10), Decimal(11))}
    assert any("same-filing conflict" in w for w in p.warnings)
    assert p.last.val == Decimal(11)  # deterministic: ordered by (filed, accession, value)


def test_repeated_identical_value_in_one_filing_is_not_a_conflict() -> None:
    [p] = dedup([occ(*FY23, 10), occ(*FY23, 10)])
    assert p.same_filing_conflicts == {}
    assert p.warnings == ()


def test_frame_mismatch_warns() -> None:
    framed = occ(*FY23, 100, "0000000001-24-000001", date(2024, 2, 1), frame="CY2023")
    later = occ(*FY23, 90, "0000000001-25-000001", date(2025, 2, 1))
    [p] = dedup([framed, later])
    assert p.frame_mismatch
    assert any("frame check" in w and "CY2023" in w for w in p.warnings)


def test_frame_agreement_is_silent() -> None:
    [p] = dedup(
        [occ(*FY23, 100, frame="CY2023"), occ(*FY23, 100, "0000000001-25-000001", date(2025, 2, 1))]
    )
    assert not p.frame_mismatch
    assert p.warnings == ()


def test_same_day_disagreement_warns() -> None:
    d = date(2024, 2, 1)
    [p] = dedup(
        [occ(*FY23, 1, "0000000001-24-000001", d), occ(*FY23, 2, "0000000001-24-000002", d)]
    )
    assert any("same date" in w for w in p.warnings)


def test_units_and_tags_never_mixed() -> None:
    ps = dedup([occ(*FY23, 1, unit="USD"), occ(*FY23, 1, unit="EUR"), occ(*FY23, 1, tag="Other")])
    assert len(ps) == 3


def test_duration_and_instant_never_mixed() -> None:
    ps = dedup([occ(*FY23, 1), occ(None, FY23[1], 1)])
    assert {p.duration_class for p in ps} == {"annual", "instant"}


# --- invariants (property-based) -------------------------------------------------------------


def _make(
    end_off: int, length: int, val: int, accn: int, filed_off: int, frame: str | None
) -> Occurrence:
    return occ(
        None if length == 0 else date(2020, 1, 1) + timedelta(days=end_off - length + 1),
        date(2020, 1, 1) + timedelta(days=end_off),
        val,
        f"0000000001-2{accn % 10}-00000{accn % 7}",
        date(2021, 1, 1) + timedelta(days=filed_off),
        frame=frame,
    )


occurrence_st = st.builds(
    _make,
    st.integers(400, 420),
    st.sampled_from([0, 90, 182, 273, 365]),
    st.integers(-5, 5),
    st.integers(0, 50),
    st.integers(0, 3),
    st.sampled_from([None, None, "CY2020"]),
)


@given(st.lists(occurrence_st, min_size=1, max_size=25), st.randoms(use_true_random=False))
def test_dedup_invariants(occs: list[Occurrence], rnd: random.Random) -> None:
    ps = dedup(occs)
    assert len(ps) == len({o.key for o in occs})
    assert sum(len(p.occurrences) for p in ps) == len(occs)
    for p in ps:
        assert all(p.first.order <= o.order <= p.last.order for o in p.occurrences)
        assert p.restated == (p.first.val != p.last.val)
        assert p.frame_mismatch == (p.framed is not None and p.framed.val != p.last.val)
    shuffled = occs[:]
    rnd.shuffle(shuffled)
    assert dedup(shuffled) == ps  # input order never matters


# --- derived Q4 ----------------------------------------------------------------------------


def year(
    start: date, end: date, annual: int, nine: int | None, quarters: list[int] | None = None
) -> list[Occurrence]:
    out = [occ(start, end, annual, "0000000001-25-000001", date(2025, 2, 1))]
    q_end = [start + timedelta(days=d) for d in (89, 180, 272)]
    if nine is not None:
        out.append(occ(start, q_end[2], nine, "0000000001-24-000003", date(2024, 11, 1)))
    if quarters:
        s = start
        for e, v in zip(q_end, quarters, strict=False):
            out.append(occ(s, e, v, "0000000001-24-000002", date(2024, 8, 1)))
            s = e + timedelta(days=1)
    return out


def test_q4_from_nine_months() -> None:
    [d] = derive_q4(dedup(year(date(2023, 1, 1), date(2023, 12, 31), 400, 290)))
    assert isinstance(d, DerivedQ4)
    assert d.method == "annual_minus_nine_months"
    assert (d.start, d.end, d.value) == (date(2023, 10, 1), date(2023, 12, 31), Decimal(110))


def test_q4_prefers_nine_months_over_quarters() -> None:
    [d] = derive_q4(dedup(year(date(2023, 1, 1), date(2023, 12, 31), 400, 290, [90, 100, 101])))
    assert isinstance(d, DerivedQ4)
    assert d.method == "annual_minus_nine_months"


def test_q4_falls_back_to_three_quarters() -> None:
    [d] = derive_q4(dedup(year(date(2023, 1, 1), date(2023, 12, 31), 400, None, [90, 100, 101])))
    assert isinstance(d, DerivedQ4)
    assert d.method == "annual_minus_three_quarters"
    assert d.value == Decimal(109)
    assert len(d.components) == 3


def test_q4_uses_last_reported_values() -> None:
    occs = year(date(2023, 1, 1), date(2023, 12, 31), 400, 290)
    occs.append(
        occ(date(2023, 1, 1), date(2023, 12, 31), 410, "0000000001-26-000001", date(2026, 2, 1))
    )
    [d] = derive_q4(dedup(occs))
    assert isinstance(d, DerivedQ4)
    assert d.value == Decimal(120)


def test_q4_gap_when_periods_do_not_align() -> None:
    occs = year(date(2023, 1, 1), date(2023, 12, 31), 400, None, [90, 100])  # only two quarters
    [g] = derive_q4(dedup(occs))
    assert isinstance(g, Q4Gap)
    assert "align" in g.reason


def test_q4_gap_when_nine_months_starts_elsewhere() -> None:
    occs = [
        occ(date(2023, 1, 1), date(2023, 12, 31), 400),
        occ(date(2023, 2, 1), date(2023, 10, 31), 290),  # nine months, different start
    ]
    [g] = derive_q4(dedup(occs))
    assert isinstance(g, Q4Gap)


def test_q4_gap_when_remainder_is_not_a_quarter() -> None:
    occs = [
        occ(date(2023, 1, 1), date(2023, 12, 31), 400),
        occ(date(2023, 1, 1), date(2023, 9, 23), 290),  # 266-day "nine months" -> 99-day remainder
    ]
    [g] = derive_q4(dedup(occs))
    assert isinstance(g, Q4Gap)
    assert "not a quarter" in g.reason


def test_q4_never_uses_other_durations() -> None:
    occs = [
        occ(date(2023, 1, 1), date(2023, 12, 31), 400),
        occ(date(2023, 1, 1), date(2023, 8, 31), 250),  # 243 days: "other"
    ]
    [g] = derive_q4(dedup(occs))
    assert isinstance(g, Q4Gap)


def test_q4_refuses_per_share_and_mixed_tags() -> None:
    with pytest.raises(ValueError, match="per-share"):
        derive_q4(dedup([occ(*FY23, 1, unit="USD/shares")]))
    with pytest.raises(ValueError, match="single tag"):
        derive_q4(dedup([occ(*FY23, 1), occ(*FY23, 1, tag="Other")]))


@given(st.integers(-(10**12), 10**12), st.integers(-(10**12), 10**12))
def test_q4_identity(annual: int, nine: int) -> None:
    [d] = derive_q4(dedup(year(date(2023, 1, 1), date(2023, 12, 31), annual, nine)))
    assert isinstance(d, DerivedQ4)
    assert d.value + d.components[0].last.val == d.annual.last.val


def test_q4_rejects_non_additive_and_unknown_duration_facts() -> None:
    for tag, unit in [
        ("WeightedAverageNumberOfSharesOutstandingBasic", "shares"),
        ("UnknownMeasure", "USD"),
    ]:
        with pytest.raises(ValueError, match="explicitly supported additive"):
            derive_q4(dedup([occ(*FY23, 100, tag=tag, unit=unit)]))
