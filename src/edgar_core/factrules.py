"""Deterministic rules for XBRL fact occurrences (SPEC data rules 1-7; ADR-0009).

Pure functions, no I/O. `get_fact_series` and the ledger's `facts_dedup` view apply the same rules,
and a test checks that they agree on every fixture.

Rules
- Period identity is (taxonomy, tag, unit, start, end). `fy`/`fp` describe the filing and are
  never used to identify or classify a period (rule 1).
- Durations are classified by length in days, counted inclusively (end - start + 1):
  quarter 84-98, half-year 175-189, nine-month 266-280, annual 357-371. Anything else is
  "other" and is never used for derivation. Facts without a start are "instant".
- Occurrences of one period are ordered by (filed, accession, value), with the remaining
  fields as tie-breakers so results never depend on input order. First reported is the
  earliest, last reported the latest; `restated` is true only when their values differ (rule 3).
- One accession reporting the same period with different values is a same-filing conflict.
- The occurrence that carries the SEC `frame` is cross-checked against the last-reported value;
  a disagreement produces a warning.
- Q4 = annual - nine-month year-to-date (same start); fallback annual - (Q1+Q2+Q3) only when no
  nine-month period aligns. Last-reported values throughout; the derived period must classify
  as a quarter. Duration facts only; never per-share units (rule 5).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

DurationClass = Literal["instant", "quarter", "half_year", "nine_months", "annual", "other"]

DURATION_RANGES: dict[DurationClass, tuple[int, int]] = {
    "quarter": (84, 98),
    "half_year": (175, 189),
    "nine_months": (266, 280),
    "annual": (357, 371),
}

# Explicitly supported additive monetary flows. Unknown tags are not safe to subtract.
ADDITIVE_FACTS = frozenset(
    ("us-gaap", tag, "USD")
    for tag in (
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "Revenues",
        "SalesRevenueNet",
        "NetCashProvidedByUsedInOperatingActivities",
    )
)

PeriodKey = tuple[str, str, str, date | None, date]


def duration_days(start: date, end: date) -> int:
    """Length of a duration in days, counting both the first and the last day."""
    return (end - start).days + 1


def classify(start: date | None, end: date) -> DurationClass:
    if start is None:
        return "instant"
    days = duration_days(start, end)
    for name, (lo, hi) in DURATION_RANGES.items():
        if lo <= days <= hi:
            return name
    return "other"


def is_per_share_unit(unit: str) -> bool:
    """True for ratio units with shares in the denominator, e.g. 'USD/shares'."""
    num, sep, den = unit.partition("/")
    return bool(sep and num) and den.strip().lower() in ("shares", "share")


@dataclass(frozen=True)
class Occurrence:
    """One reported fact: one row of companyfacts / companyconcept."""

    taxonomy: str
    tag: str
    unit: str
    start: date | None
    end: date
    val: Decimal
    accn: str
    fy: int | None
    fp: str | None
    form: str | None
    filed: date
    frame: str | None
    source_url: str
    retrieved_at: datetime

    @property
    def key(self) -> PeriodKey:
        return (self.taxonomy, self.tag, self.unit, self.start, self.end)

    @property
    def order(self) -> tuple[date, str, Decimal, str, str, str, int]:
        """Total order: (filed, accession, value), then the remaining fields so that equal keys
        never depend on input order. The ledger view uses the same ORDER BY."""
        return (
            self.filed,
            self.accn,
            self.val,
            self.frame or "",
            self.form or "",
            self.fp or "",
            self.fy or 0,
        )


@dataclass(frozen=True)
class PeriodFacts:
    """Every occurrence of one period, with the de-duplication rules applied."""

    occurrences: tuple[Occurrence, ...]  # ordered by (filed, accession, value)
    same_filing_conflicts: dict[str, tuple[Decimal, ...]]
    warnings: tuple[str, ...] = field(default=())

    @property
    def first(self) -> Occurrence:
        return self.occurrences[0]

    @property
    def last(self) -> Occurrence:
        return self.occurrences[-1]

    @property
    def taxonomy(self) -> str:
        return self.last.taxonomy

    @property
    def tag(self) -> str:
        return self.last.tag

    @property
    def unit(self) -> str:
        return self.last.unit

    @property
    def start(self) -> date | None:
        return self.last.start

    @property
    def end(self) -> date:
        return self.last.end

    @property
    def duration_class(self) -> DurationClass:
        return classify(self.start, self.end)

    @property
    def duration_days(self) -> int | None:
        return None if self.start is None else duration_days(self.start, self.end)

    @property
    def restated(self) -> bool:
        return self.first.val != self.last.val

    @property
    def framed(self) -> Occurrence | None:
        """The latest occurrence carrying an SEC frame, if any."""
        framed = [o for o in self.occurrences if o.frame is not None]
        return framed[-1] if framed else None

    @property
    def frame_mismatch(self) -> bool:
        f = self.framed
        return f is not None and f.val != self.last.val


def dedup(occurrences: Iterable[Occurrence]) -> list[PeriodFacts]:
    """Group occurrences by period and apply the rules. Sorted by (end, start)."""
    groups: dict[PeriodKey, list[Occurrence]] = defaultdict(list)
    for o in occurrences:
        groups[o.key].append(o)
    out: list[PeriodFacts] = []
    for occ in groups.values():
        occ.sort(key=lambda o: o.order)
        by_accn: dict[str, set[Decimal]] = defaultdict(set)
        for o in occ:
            by_accn[o.accn].add(o.val)
        conflicts = {a: tuple(sorted(v)) for a, v in by_accn.items() if len(v) > 1}
        warnings: list[str] = []
        for accn, vals in conflicts.items():
            warnings.append(
                f"same-filing conflict: {accn} reports {', '.join(str(v) for v in vals)} for "
                "this period"
            )
        last = occ[-1]
        same_day = [o for o in occ if o.filed == last.filed and o.accn != last.accn]
        if any(o.val != last.val for o in same_day):
            warnings.append(
                f"filings on the same date ({last.filed}) report different values; "
                "the later accession number is treated as last reported"
            )
        pf = PeriodFacts(tuple(occ), conflicts, ())
        if pf.frame_mismatch:
            f = pf.framed
            assert f is not None
            warnings.append(
                f"frame check: the occurrence carrying frame {f.frame} ({f.accn}) reports "
                f"{f.val}, but the last-reported value is {last.val} ({last.accn})"
            )
        out.append(PeriodFacts(tuple(occ), conflicts, tuple(warnings)))
    out.sort(key=lambda p: (p.end, p.start or p.end, p.taxonomy, p.tag, p.unit))
    return out


# --- derived Q4 ----------------------------------------------------------------------------

Q4Method = Literal["annual_minus_nine_months", "annual_minus_three_quarters"]


@dataclass(frozen=True)
class DerivedQ4:
    annual: PeriodFacts
    start: date
    end: date
    value: Decimal
    method: Q4Method
    components: tuple[PeriodFacts, ...]  # nine-month, or Q1, Q2, Q3


@dataclass(frozen=True)
class Q4Gap:
    annual: PeriodFacts
    reason: str


def _next_day(d: date) -> date:
    return d + timedelta(days=1)


def derive_q4(periods: Iterable[PeriodFacts]) -> list[DerivedQ4 | Q4Gap]:
    """One entry per annual period: a derived Q4 or the reason it can't be derived."""
    ps = [p for p in periods if p.start is not None]
    units = {p.unit for p in ps}
    if any(is_per_share_unit(u) for u in units):
        raise ValueError("per-share items are never derived")
    if len({(p.taxonomy, p.tag, p.unit) for p in ps}) > 1:
        raise ValueError("derive_q4 needs periods of a single tag and unit")
    if any((p.taxonomy, p.tag, p.unit) not in ADDITIVE_FACTS for p in ps):
        raise ValueError("Q4 derivation requires an explicitly supported additive fact")
    by_start: dict[date, list[PeriodFacts]] = defaultdict(list)
    for p in ps:
        assert p.start is not None
        by_start[p.start].append(p)

    out: list[DerivedQ4 | Q4Gap] = []
    for annual in (p for p in ps if p.duration_class == "annual"):
        assert annual.start is not None
        nine = [
            p
            for p in by_start[annual.start]
            if p.duration_class == "nine_months" and p.end < annual.end
        ]
        if len(nine) > 1:
            out.append(Q4Gap(annual, "more than one nine-month period starts with the year"))
            continue
        if nine:
            q4_start = _next_day(nine[0].end)
            components: tuple[PeriodFacts, ...] = (nine[0],)
            value = annual.last.val - nine[0].last.val
            method: Q4Method = "annual_minus_nine_months"
        else:
            chain: list[PeriodFacts] = []
            cursor = annual.start
            for _ in range(3):
                q = [p for p in by_start.get(cursor, []) if p.duration_class == "quarter"]
                if len(q) != 1:
                    break
                chain.append(q[0])
                cursor = _next_day(q[0].end)
            if len(chain) != 3 or chain[-1].end >= annual.end:
                out.append(
                    Q4Gap(
                        annual,
                        f"no nine-month period and no contiguous Q1-Q3 starting {annual.start} "
                        f"align with the annual period {annual.start}..{annual.end}",
                    )
                )
                continue
            q4_start = _next_day(chain[-1].end)
            components = tuple(chain)
            value = annual.last.val - sum((q.last.val for q in chain), Decimal(0))
            method = "annual_minus_three_quarters"
        if classify(q4_start, annual.end) != "quarter":
            out.append(
                Q4Gap(
                    annual,
                    f"the remainder {q4_start}..{annual.end} "
                    f"({duration_days(q4_start, annual.end)} days) is not a quarter",
                )
            )
            continue
        out.append(DerivedQ4(annual, q4_start, annual.end, value, method, components))
    return out
