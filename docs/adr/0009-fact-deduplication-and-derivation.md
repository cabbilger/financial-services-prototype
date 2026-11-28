# ADR-0009: Fact de-duplication, restatements and derived Q4

- Status: Accepted
- Date: 2026-11-28
- Deciders: maintainer

## Context
The same XBRL fact is reported many times: as current-period values, as comparatives in later
filings, and in amendments (SPEC data rules 1–7). `fy`/`fp` describe the filing, not the period;
a 10-Q tags both its three-month and its nine-month column `fp=Q3`. 10-Q income and cash-flow
facts are year-to-date, so a fourth-quarter value has to be derived.

## Decision
Implemented in `edgar_core.factrules` and, identically, in the ledger view `facts_dedup`.

1. **Period identity:** (taxonomy, tag, unit, start, end). Units, tags, and duration vs instant
   are never mixed.
2. **Duration classes** by length in days, counted inclusively (`end - start + 1`):

   | Class | Days |
   |---|---|
   | quarter | 84–98 |
   | half_year | 175–189 |
   | nine_months | 266–280 |
   | annual | 357–371 |
   | other | anything else (never used for derivation) |
   | instant | no start date |

   52- and 53-week years (364 and 371 days) are annual.
3. **Order of occurrences:** (filed, accession, value), then frame, form, fp and fy as
   tie-breakers, so the result never depends on input order.
4. **First reported** = earliest; **last reported** = latest; the series value is last reported.
   `restated` is true only when the first and last values differ. A value that changed and then
   reverted is not "restated", but every occurrence is kept.
5. **Same-filing conflict:** one accession reports the period with different values. The point
   is flagged and warned.
6. **Same-day filings** with different values produce a warning: the later accession number is
   treated as last reported.
7. **Frame cross-check:** the latest occurrence carrying an SEC `frame` is compared with the
   last-reported value. A disagreement produces a warning.
8. **Derived Q4:**
   - Q4 = annual minus the nine-month year-to-date value with the same start date.
   - Only if no such nine-month value exists: annual minus contiguous Q1, Q2 and Q3 starting
     with the year.
   - Last-reported values throughout, all from one tag.
   - The remainder must classify as a quarter.
   - Duration items only. Never per-share units (EPS returns NotFound with the reason).
   - Derived points are labelled `derived`, with the method and the component accessions.
   - Annual periods that can't be derived are listed with their reason. If none can be derived,
     the result is NotFound.

## Consequences
Restatements and conflicts are visible instead of silently resolved. A Q4 is not derived
across a tag change within a year (for example Apple FY2017, whose annual and nine-month values
sit under different tags); those years are reported as gaps.

## Verification
- `tests/unit/test_factrules.py`: boundaries, properties (including input-order independence),
  synthetic conflicts.
- `tests/unit/test_fact_series.py`: real restatements (Repligen revenue, Axon current
  liabilities) and real derivations (Apple).
- `tests/unit/test_facts_agreement.py`: view and series agree on every fixture.
