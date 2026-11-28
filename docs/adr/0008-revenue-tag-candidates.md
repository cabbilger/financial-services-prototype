# ADR-0008: Revenue tag candidates and the bank/insurer exclusion

- Status: Accepted
- Date: 2026-11-28
- Deciders: maintainer

## Context
Companies report revenue under different us-gaap tags, and the same company can change tags
over time (SPEC data rule 9). In the fixtures, Axon moved from `SalesRevenueNet` to a
contract-with-customers tag, and Repligen moved from `Revenues` to one. Some companies report
two tags for the same period with different meanings: ADM's FY2022 `Revenues` is
101,556,000,000, while its `RevenueFromContractWithCustomerExcludingAssessedTax` is
27,606,000,000. For banks and insurers, a single "revenue" figure is not well defined (interest
income, premiums, fees).

## Decision
The named item `revenue` tries these tags, in this order, **per period**:
1. `RevenueFromContractWithCustomerExcludingAssessedTax`
2. `RevenueFromContractWithCustomerIncludingAssessedTax`
3. `Revenues`
4. `SalesRevenueNet`

For each period, the first tag that reports it is used, and the tag is recorded on the point.
Every candidate tag that reports the period is listed in `alternatives`. If `Revenues` and a
contract-with-customers tag (1 or 2) both report the period with different last-reported values,
the point has `tag_conflict = true` and a warning: the value is returned with the flag, never
silently picked.

Generic revenue returns NotFound for these SIC codes (from the company's submissions file):

| Group | SIC codes |
|---|---|
| Banks | 6020, 6021, 6022, 6029, 6035, 6036 |
| Insurers | 6311, 6321, 6324, 6331, 6351, 6361, 6399, 6411 |

The rule applies only to the named item; an explicit tag such as `us-gaap:Revenues` is always
returned. Other financial SIC codes (for example 6199 finance services, 6798 REITs) are not
excluded.

A tag a company never used returns 404 from companyconcept (verified 2026-11-28 and recorded as
404 evidence fixtures). That is treated as "tag absent", not as an error.

## Consequences
Selection is transparent: every point names its tag and its alternatives. ADM's conflicting
periods are visible to the caller. The SIC list may need additions; a change requires a new ADR.

## Verification
`tests/unit/test_fact_series.py`: ADM conflict, Repligen agreement, Axon tag switch, Apple's three
tags, bank (CCBG, 6022) and insurer (NI Holdings, 6331) NotFound.
