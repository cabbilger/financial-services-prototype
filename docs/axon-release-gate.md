# Axon FY2024 release gate

The release requires three independently verified entries in `tests/golden/golden_values.yaml`.
For each entry use `company: "Axon Enterprise, Inc."`, `cik: "0001069183"`,
`item: "total current liabilities"`, `tag: "us-gaap:LiabilitiesCurrent"`, `unit: "USD"`,
`period_start: ""`, and `period_end: "2024-12-31"`. Enter the balance-sheet amount in
base USD, the accession and source document URL below, and your own `verified_by` and
`verified_on`. The statement values are displayed in thousands. All three are Item 8,
Consolidated Balance Sheets, Total current liabilities, December 31, 2024 column.

| Filing | source_accession | expected_value | source_document_url |
| --- | --- | --- | --- |
| Original 2024 10-K | 0001069183-25-000019 | 997586000 | https://www.sec.gov/Archives/edgar/data/1069183/000106918325000019/axon-20241231.htm |
| 2024 10-K/A | 0001069183-25-000075 | 1677875000 | https://www.sec.gov/Archives/edgar/data/1069183/000106918325000075/axon-20241231.htm |
| 2025 10-K comparative | 0001628280-26-011360 | 1677875000 | https://www.sec.gov/Archives/edgar/data/1069183/000162828026011360/axon-20251231.htm |

The amendment's Note 1, Organization and Summary of Significant Accounting Policies,
Restatement of Previously Issued Financial Statements, explains the convertible-note
reclassification and shows the reported, adjustment, and restated balance-sheet amounts.

The normal offline suite skips missing maintainer values. For release, run the following with
fixtures available; both completeness and exact engine value/accession tests must pass:

```powershell
$env:AXON_RELEASE_GATE = "1"
$env:EDGAR_OFFLINE = "1"
uv run --locked pytest tests/unit/test_golden.py
```

A green ordinary CI run does not establish this release gate. The three source filings and their provenance sidecars are recorded as fixtures.
The candidate build still needs to consume and verify these pinned filing documents.
