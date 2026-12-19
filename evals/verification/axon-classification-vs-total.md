# axon-classification-vs-total

Status: pending maintainer verification.

How much did Axon’s restatement increase December 2024 current liabilities, and did it change total liabilities?

## Evidence checklist

- [ ] **Original current liabilities** — Axon FY2024 Form 10-K, accession `0001069183-25-000019`, document `axon-20241231.htm`, Item 8, Financial Statements, Consolidated Balance Sheets, row or field **Total current liabilities**, column **December 31, 2024 (USD thousands)**. Check provisional observation **997586**. [Open source](https://www.sec.gov/Archives/edgar/data/1069183/000106918325000019/axon-20241231.htm).
- [ ] **Amended current liabilities** — Axon FY2024 Form 10-K/A, accession `0001069183-25-000075`, document `axon-20241231.htm`, Item 8, Financial Statements, Consolidated Balance Sheets, row or field **Total current liabilities**, column **December 31, 2024 (USD thousands)**. Check provisional observation **1677875**. [Open source](https://www.sec.gov/Archives/edgar/data/1069183/000106918325000075/axon-20241231.htm).
- [ ] **Convertible notes transfer** — Axon FY2024 Form 10-K/A, accession `0001069183-25-000075`, document `axon-20241231.htm`, Item 8, Note 1, Restatement of previously issued financial statements, Consolidated Balance Sheets restatement comparison, row or field **Convertible notes, net and Total current liabilities, restatement effects**, column **December 31, 2024, as previously reported and as restated (USD thousands)**. Check provisional observation **680289 long-term to current**. [Open source](https://www.sec.gov/Archives/edgar/data/1069183/000106918325000075/axon-20241231.htm).
- [ ] **Original total liabilities** — Axon FY2024 Form 10-K, accession `0001069183-25-000019`, document `axon-20241231.htm`, Item 8, Financial Statements, Consolidated Balance Sheets, row or field **Total liabilities**, column **December 31, 2024 (USD thousands)**. Check provisional observation **2146923**. [Open source](https://www.sec.gov/Archives/edgar/data/1069183/000106918325000019/axon-20241231.htm).
- [ ] **Amended total liabilities** — Axon FY2024 Form 10-K/A, accession `0001069183-25-000075`, document `axon-20241231.htm`, Item 8, Financial Statements, Consolidated Balance Sheets, row or field **Total liabilities**, column **December 31, 2024 (USD thousands)**. Check provisional observation **2146923**. [Open source](https://www.sec.gov/Archives/edgar/data/1069183/000106918325000075/axon-20241231.htm).

## Offline references

- [axon-20241231.htm recorded fixture](../../tests/fixtures/doc_0001069183-25-000019_axon-20241231.htm)
  [Capture metadata](../../tests/fixtures/doc_0001069183-25-000019_axon-20241231.htm.meta.json)
- [axon-20241231.htm recorded fixture](../../tests/fixtures/doc_0001069183-25-000075_axon-20241231.htm)
  [Capture metadata](../../tests/fixtures/doc_0001069183-25-000075_axon-20241231.htm.meta.json)
- [axon-20241231.htm recorded fixture](../../tests/fixtures/doc_0001069183-25-000075_axon-20241231.htm)
  [Capture metadata](../../tests/fixtures/doc_0001069183-25-000075_axon-20241231.htm.meta.json)

## Final checks

- [ ] Reproduce the answer. 1677875 - 997586 = 680289 USD thousand; the long-term Notes decrease by the same amount and total liabilities are unchanged.
- [ ] Verify the period, units and scale, and confirm the deceptive answer fails the stated criterion.
- [ ] After checking the sources, enter your name and date in the JSONL record.
