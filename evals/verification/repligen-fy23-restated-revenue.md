# repligen-fy23-restated-revenue

Status: pending maintainer verification.

What FY2023 total revenue did Repligen report in its November 2024 Form 10-K/A?

## Evidence checklist

- [ ] **Restated FY2023 total revenue**. [Repligen FY2023 Form 10-K/A](https://www.sec.gov/Archives/edgar/data/730272/000095017024127842/rgen-20231231.htm), accession `0000950170-24-127842`, filed 2024-11-18, document `rgen-20231231.htm`, Part II, Item 8, Consolidated Statements of Comprehensive Income (Loss). Verify row or field **Total revenue, December 31, 2023**, column **Year ended December 31, 2023 (USD thousands)**, provisional observation **632362**.
- [ ] **Originally reported FY2023 total revenue**. [Repligen FY2023 Form 10-K](https://www.sec.gov/Archives/edgar/data/730272/000095017024018809/rgen-20231231.htm), accession `0000950170-24-018809`, filed 2024-02-22, document `rgen-20231231.htm`, Part II, Item 8, Consolidated Statements of Comprehensive Income. Verify row or field **Total revenue, December 31, 2023**, column **Year ended December 31, 2023 (USD thousands)**, provisional observation **638764**.
- [ ] **Revenue restatement adjustment**. [Repligen FY2023 Form 10-K/A](https://www.sec.gov/Archives/edgar/data/730272/000095017024127842/rgen-20231231.htm), accession `0000950170-24-127842`, filed 2024-11-18, document `rgen-20231231.htm`, Part II, Item 8, Note 1, Restatement of Previously Issued Financial Statements. Verify row or field **Total revenue, adjustment between as reported and as restated**, column **FY2023 as reported and as restated (USD thousands)**, provisional observation **-6402**.

## Offline cross-checks

- [Recorded filing index for the amendment](../../tests/fixtures/filing_index_0000950170-24-127842.json). Confirm form and primary document.
- [Recorded Company Concept facts](../../tests/fixtures/companyconcept_CIK0000730272_RevenueFromContractWithCustomerIncludingAssessedTax.json). Filter the USD facts to the FY2023 period and compare the two accessions. Values in this fixture are base USD.

## Final checks

- [ ] Reproduce the answer. Select the amended FY2023 total revenue row: 632,362 USD thousand.
- [ ] Confirm the reporting period, units, and scale.
- [ ] After independently checking the sources, enter your name and date in the JSONL record.
