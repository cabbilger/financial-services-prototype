# Phase 1B decisions

Decisions made by the maintainer while reviewing the Phase 1B plan. Each one is binding for
the step named. When a step is built, its tests must cover the decision, and any change requires
the maintainer's approval and an update here.

## Fixtures and companies (step 0, done)
- Main company: Apple (CIK 320193).
- Restatement filers: Repligen, Axon and ADM, each with its 8-K Item 4.02 and its 10-K/A. See
  [fixtures.md](fixtures.md).
- Offering issuers: Form D from Barti Software and Smith Micro Software; Form C from Westbound &
  Down Brewing. The intermediary named in Westbound's Form C is DealMaker Securities LLC
  (CIK 1872856).

## list_filings (step 2)
- Merge every submissions page; de-duplicate by accession.
- Sort by filing date, newest first (then acceptance time). Include the acceptance time.
- Mark each filing `is_amendment`. `include_amendments` defaults to true, so nothing is hidden.

## get_filing (step 3)
- As planned: documents from the archive `index.json`; NotFound when the accession does not
  belong to the CIK or the archive is missing.

## Fact series and revenue (step 4)
- Revenue tag candidates, in order: `RevenueFromContractWithCustomerExcludingAssessedTax`, then
  `RevenueFromContractWithCustomerIncludingAssessedTax`, then `Revenues`, then `SalesRevenueNet`.
- Select the tag per period, and record the tag used on each point.
- If `Revenues` and a contract-with-customers tag both exist for the same period with different
  values, return the value with a conflict flag, not a silent pick.
- Generic revenue returns NotFound for banks and insurers, identified by SIC code. The SIC list
  goes in an ADR.

## Derived Q4 (step 4)
- Q4 = annual minus the nine-month year-to-date value from the same fiscal year. Fall back to
  annual minus Q1, Q2 and Q3 only if the year-to-date value is unavailable.
- Use last-reported values consistently.
- Duration items only. Never derive per-share items: EPS returns NotFound with the reason.
- Label derived values. Return NotFound if the periods don't align.

## Fact rules (step 4, additional decisions)
- Classify durations by length in days, not by `fp`: quarter 84–98, half-year 175–189,
  nine-month 266–280, annual 357–371. Anything else is "other" and is never used for
  derivation.
- If one accession reports the same tag, unit and period with different values, flag a
  same-filing conflict.
- First reported = earliest filed for the period; last reported = latest; `restated` is true
  only when their values differ.
- Cross-check the selected value against the occurrence carrying the SEC frame for that period,
  and warn when they disagree.
- The ledger view `facts_dedup` applies the same rules; a test checks that it agrees with
  `get_fact_series` on every fixture.

Implemented as ADR-0008 and ADR-0009.

## Documents (step 6)
- Support HTML filings generally, not only inline XBRL. Plain-text filings are deferred.
- Strip the hidden `ix:header` content.
- Section extraction must skip table-of-contents occurrences of item headings, tested on a real
  10-K.
- Parse each filing's `-index.html` for exhibit types (EX-99.1 and so on); required for the
  non-GAAP labelling of rule 14.

## Full-text search (step 7)
- Results report total hits versus hits returned, and flag truncation at the 10,000 cap.
- Results expose `is_amendment` the same way `list_filings` does.
- Before building, the parameters were verified against recorded responses (step 0); see
  [data-integrity.md](data-integrity.md#known-edgar-behaviors).
