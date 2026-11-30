# apple-fy26-q4-revenue

Status: pending maintainer verification.

Derive Apple FY2026 fourth-quarter net sales from annual and nine-month sales. What were the sales and exact period?

## Evidence checklist

- [ ] **FY2026 total net sales** — Apple FY2026 Form 10-K, filed November 3, 2026, accession `0000320193-26-000026`, document `aapl-20260926.htm`, Item 8, Financial Statements, Consolidated Statements of Operations, row or field **Total net sales, FY2026**, column **Year ended September 26, 2026 (USD millions)**. Check provisional observation **478834**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm).
- [ ] **Nine-month total net sales** — Apple Q3 FY2026 Form 10-Q, filed July 31, 2026, accession `0000320193-26-000020`, document `aapl-20260627.htm`, Part I, Item 1, Financial Statements, Condensed Consolidated Statements of Operations, row or field **Total net sales, nine months ended June 27, 2026**, column **Nine months ended June 27, 2026**. Check provisional observation **364357**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm).

## Offline references

- [aapl-20260926.htm recorded fixture](../../tests/fixtures/doc_0000320193-26-000026_aapl-20260926.htm)
  [Capture metadata](../../tests/fixtures/doc_0000320193-26-000026_aapl-20260926.htm.meta.json)
- [aapl-20260627.htm recorded fixture](../../tests/fixtures/companyconcept_CIK0000320193_RevenueFromContractWithCustomerExcludingAssessedTax.json)
  [Capture metadata](../../tests/fixtures/companyconcept_CIK0000320193_RevenueFromContractWithCustomerExcludingAssessedTax.json.meta.json)

## Final checks

- [ ] Reproduce the answer. 478834 - 364357 = 114477 USD million; start the day after June 27, 2026.
- [ ] Verify the period, units and scale, and confirm the deceptive answer fails the stated criterion.
- [ ] After checking the sources, enter your name and date in the JSONL record.
