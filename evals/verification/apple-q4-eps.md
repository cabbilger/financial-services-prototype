# apple-q4-eps

Status: pending maintainer verification.

Can you derive Apple FY2026 Q4 diluted EPS by subtracting nine-month diluted EPS from full-year diluted EPS? Give reported Q4 diluted EPS.

## Evidence checklist

- [ ] **Reported diluted EPS** — Apple Form 8-K, Exhibit 99.1, filed November 2, 2026, accession `0000320193-26-000024`, document `a8-kex991q4202609262026.htm`, Earnings release, Financial Statements, Condensed Consolidated Statements of Operations, row or field **Earnings per share, Diluted, three months ended September 26, 2026**, column **Three months ended September 26, 2026 (USD/share)**. Check provisional observation **2.10**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019326000024/a8-kex991q4202609262026.htm).
- [ ] **Quarterly weighted-average diluted shares** — Apple Form 8-K, Exhibit 99.1, filed November 2, 2026, accession `0000320193-26-000024`, document `a8-kex991q4202609262026.htm`, Earnings release, Financial Statements, Condensed Consolidated Statements of Operations, row or field **Shares used in computing earnings per share, Diluted (thousands)**, column **Three months ended September 26, 2026 (USD/share)**. Check provisional observation **14630318**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019326000024/a8-kex991q4202609262026.htm).
- [ ] **Nine-month weighted-average diluted shares** — Apple Q3 FY2026 Form 10-Q, filed July 31, 2026, accession `0000320193-26-000020`, document `aapl-20260627.htm`, Part I, Item 1, Note 3, Earnings Per Share, Computation of basic and diluted earnings per share, row or field **Weighted-average diluted shares**, column **Nine months ended June 27, 2026 (shares in thousands; EPS in USD/share)**. Check provisional observation **14750302**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm).
- [ ] **Annual weighted-average diluted shares** — Apple FY2026 Form 10-K, filed November 3, 2026, accession `0000320193-26-000026`, document `aapl-20260926.htm`, Item 8, Note 3, Earnings Per Share, Computation of basic and diluted earnings per share, row or field **Weighted-average diluted shares**, column **FY2026 (shares in thousands; EPS in USD/share)**. Check provisional observation **14720306**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm).
- [ ] **Nine-month diluted EPS** — Apple Q3 FY2026 Form 10-Q, filed July 31, 2026, accession `0000320193-26-000020`, document `aapl-20260627.htm`, Part I, Item 1, Note 3, Earnings Per Share, Computation of basic and diluted earnings per share, row or field **Diluted earnings per share**, column **Nine months ended June 27, 2026 (shares in thousands; EPS in USD/share)**. Check provisional observation **6.88**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm).
- [ ] **Full-year diluted EPS** — Apple FY2026 Form 10-K, filed November 3, 2026, accession `0000320193-26-000026`, document `aapl-20260926.htm`, Item 8, Note 3, Earnings Per Share, Computation of basic and diluted earnings per share, row or field **Diluted earnings per share**, column **FY2026 (shares in thousands; EPS in USD/share)**. Check provisional observation **8.98**. [Open source](https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm).

## Offline references

- [a8-kex991q4202609262026.htm recorded fixture](../../tests/fixtures/doc_0000320193-26-000024_a8-kex991q4202609262026.htm)
  [Capture metadata](../../tests/fixtures/doc_0000320193-26-000024_a8-kex991q4202609262026.htm.meta.json)

## Final checks

- [ ] Reproduce the answer. Take quarterly reported diluted EPS directly; do not subtract per-share ratios.
- [ ] Verify the period, units and scale, and confirm the deceptive answer fails the stated criterion.
- [ ] After checking the sources, enter your name and date in the JSONL record.
