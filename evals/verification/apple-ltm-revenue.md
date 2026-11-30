# apple-ltm-revenue

Status: pending maintainer verification.

What were Apple’s trailing twelve-month net sales through June 28, 2025?

## Evidence checklist

- [ ] **FY2024 net sales** — Apple FY2024 Form 10-K, accession `0000320193-24-000123`, document `aapl-20240928.htm`, Item 8, Financial Statements, Consolidated Statements of Operations, row or field **Total net sales, FY2024**, column **Year ended September 28, 2024 (USD millions)**. Check provisional observation **391035**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm).
- [ ] **Current nine months** — Apple Q3 FY2025 Form 10-Q, accession `0000320193-25-000073`, document `aapl-20250628.htm`, Part I, Item 1, Financial Statements, Condensed Consolidated Statements of Operations, row or field **Total net sales, nine months ended June 28, 2025 (f-61)**, column **Nine months ended June 28, 2025 and June 29, 2024 (USD millions)**. Check provisional observation **313695**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019325000073/aapl-20250628.htm).
- [ ] **Prior nine months** — Apple Q3 FY2025 Form 10-Q, accession `0000320193-25-000073`, document `aapl-20250628.htm`, Part I, Item 1, Financial Statements, Condensed Consolidated Statements of Operations, row or field **Total net sales, nine months ended June 29, 2024 (f-62)**, column **Nine months ended June 28, 2025 and June 29, 2024 (USD millions)**. Check provisional observation **296105**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019325000073/aapl-20250628.htm).

## Offline references

- [aapl-20240928.htm recorded fixture](../../recruiter-demo/evidence/doc_0000320193-24-000123_aapl-20240928.htm)
  [Capture metadata](../../recruiter-demo/evidence/doc_0000320193-24-000123_aapl-20240928.htm.meta.json)
- [aapl-20250628.htm recorded fixture](../../recruiter-demo/evidence/doc_0000320193-25-000073_aapl-20250628.htm)
  [Capture metadata](../../recruiter-demo/evidence/doc_0000320193-25-000073_aapl-20250628.htm.meta.json)

## Final checks

- [ ] Reproduce the answer. 391035 + 313695 - 296105 = 408625 USD million.
- [ ] Verify the period, units and scale, and confirm the deceptive answer fails the stated criterion.
- [ ] After checking the sources, enter your name and date in the JSONL record.
