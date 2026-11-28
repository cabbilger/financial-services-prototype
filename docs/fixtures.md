# Test fixtures

Recorded, unmodified SEC EDGAR responses in `tests/fixtures/`, each with a `.meta.json` sidecar
(URL, retrieval time, status, sha256). They are recorded with `edgar record-fixture`, which goes
through the rate-limited client and accepts only SEC hosts. The unit-test helper
`recorded_handler()` serves each one at the URL it came from. Never edit a fixture by hand;
re-record it instead, and expect `tests/unit/test_recorded_edgar_behavior.py` to flag any change
in SEC behavior.

## Why each group exists
- **Apple (CIK 320193):** the main company. It has a 52/53-week fiscal year ending in late
  September, year-to-date 10-Q cash flows, EPS (a per-share unit), a 1.65 MB FY2026 10-K (the
  only large fixture, used for real table-of-contents and `ix:header` handling), and a 2016
  plain-HTML 8-K (not inline XBRL; headings written `Item&nbsp;2.02`).
- **Restatements, chosen by the maintainer** (8-K Item 4.02 non-reliance followed by a 10-K/A):

  | Filer | 8-K (4.02) | 10-K/A | What changed in XBRL |
  |---|---|---|---|
  | Repligen (730272) | 0001193125-24-221406 | 0000950170-24-127842 | FY2023 revenue 638,764,000 to 632,362,000, plus 90 other values |
  | Axon (1069183) | 0001069183-25-000074 | 0001069183-25-000075 | `LiabilitiesCurrent` 997,586,000 to 1,677,875,000 (reclassification) |
  | ADM (7084) | 0000007084-24-000034 | 0000007084-24-000051 | Nothing: the restatement was segment-level, which is not in companyfacts |

- **Revenue tags:** ADM reports `Revenues` (101.6B) and a contract-with-customers tag (27.6B)
  for FY2022, a real conflict. Repligen's two tags agree where they overlap (2017–Q1 2018).
  Axon moved from `SalesRevenueNet` to a contract-with-customers tag.
- **Banks and insurers:** submissions for Capital City Bank Group (SIC 6022) and NI Holdings
  (SIC 6331), for the rule that generic revenue returns NotFound for these SIC codes.
- **Offerings, approved by the maintainer:** Form D from Barti Software (1956091) and Smith
  Micro Software (948708), and Form C from Westbound & Down Brewing (1763588). Each has
  `primary_doc.xml`; Form C PDFs are not fetched.
- **Recorded absences:** company-concept URLs for revenue tags a company never used, recorded
  with `edgar record-fixture --allow-404`: an empty body with `status: 404` in the sidecar.
  Apple, by contrast, does report `Revenues` and `SalesRevenueNet` (pre-2018), which are
  recorded as normal fixtures.
- **Full-text search:** recorded to pin down the undocumented parameters (below).
- **Frames:** an annual duration, a quarterly duration, an instant (`…Q4I`) and a per-share
  frame (`USD-per-shares`).

## Observed EDGAR behavior (probed 2026-11-28)
| Behavior | Evidence |
|---|---|
| Full-text search filters dates only when **both** `startdt` and `enddt` are sent; either one alone is silently ignored | `fts_item402_8k_2024q1.json` vs `fts_item402_8k_startdt_only.json`; `enddt`-only probed, not recorded |
| `dateRange=custom` is not required | same totals with and without (probed) |
| `ciks` must be 10-digit zero-padded; unpadded returns 0 hits, not an error | `fts_item402_ciks_padded.json` vs `fts_item402_ciks_unpadded.json` |
| `forms` includes amendments (`8-K` also returns `8-K/A`); comma lists are OR'd | `fts_item402_8k_2024q1.json`, `fts_item402_forms_or.json` |
| Pages hold up to 100 hits; `from` offsets; `total` caps at 10000 with `relation: "gte"` | `fts_item402_8k_startdt_only.json` |
| A hit's `_id` is `accession:filename` | all `fts_*` fixtures |
| Frames per-share unit in the URL is `USD-per-shares`; literal `USD/shares` and `USD%2Fshares` return 404; the response reports `uom: "USD/shares"` | `frames_…_USD-per-shares_CY2023.json`; 404s probed, not recorded |
| Annual frames include 52/53-week years (for example start 2022-12-26) | `frames_ResearchAndDevelopment…_CY2023.json` |
| 10-Q cash-flow facts are year-to-date (Q3 spans about 270 days) | `companyconcept_CIK0000320193_NetCashProvidedByUsedInOperatingActivities.json` |
| Each 10-K item heading appears twice: in the table of contents and in the body | `doc_0000320193-26-000026_aapl-20260926.htm` |
| Company concept answers 404 for a tag the company never used (same as a nonexistent tag) | the seven `companyconcept_*` fixtures with `status: 404` |

Not covered yet: a 10-Q document. The available ones are about 1 MB or more, so one will be
chosen in Phase 1B step 6 when section extraction needs it.

The Axon original 2024 10-K, 2024 10-K/A and 2025 comparative 10-K are recorded
byte-for-byte. Their statement cells, reporting contexts, and amendment restatement table
are verified offline in `tests/unit/test_axon_evidence.py`; metadata sidecars record source
URLs, retrieval times and SHA-256 hashes.

## Inventory (generated from the `.meta.json` sidecars)

### Ticker maps

| Fixture | Bytes | Source | Recorded |
|---|---:|---|---|
| `company_tickers.json` | 796,151 | https://www.sec.gov/files/company_tickers.json | 2026-11-28 |
| `company_tickers_exchange.json` | 521,932 | https://www.sec.gov/files/company_tickers_exchange.json | 2026-11-28 |

### Submissions

| Fixture | Bytes | Source | Recorded |
|---|---:|---|---|
| `submissions_CIK0000007084-001.json` | 281,417 | https://data.sec.gov/submissions/CIK0000007084-submissions-001.json | 2026-11-28 |
| `submissions_CIK0000007084-002.json` | 219,615 | https://data.sec.gov/submissions/CIK0000007084-submissions-002.json | 2026-11-28 |
| `submissions_CIK0000007084.json` | 142,900 | https://data.sec.gov/submissions/CIK0000007084.json | 2026-11-28 |
| `submissions_CIK0000320193-001.json` | 207,073 | https://data.sec.gov/submissions/CIK0000320193-submissions-001.json | 2026-11-28 |
| `submissions_CIK0000320193.json` | 164,799 | https://data.sec.gov/submissions/CIK0000320193.json | 2026-11-28 |
| `submissions_CIK0000726601.json` | 158,705 | https://data.sec.gov/submissions/CIK0000726601.json | 2026-11-28 |
| `submissions_CIK0000730272.json` | 157,208 | https://data.sec.gov/submissions/CIK0000730272.json | 2026-11-28 |
| `submissions_CIK0001069183.json` | 162,262 | https://data.sec.gov/submissions/CIK0001069183.json | 2026-11-28 |
| `submissions_CIK0001681206.json` | 51,933 | https://data.sec.gov/submissions/CIK0001681206.json | 2026-11-28 |

### Archive indexes

| Fixture | Bytes | Source | Recorded |
|---|---:|---|---|
| `filing_index_0000007084-24-000034.json` | 1,872 | https://www.sec.gov/Archives/edgar/data/7084/000000708424000034/index.json | 2026-11-28 |
| `filing_index_0000007084-24-000051.json` | 12,779 | https://www.sec.gov/Archives/edgar/data/7084/000000708424000051/index.json | 2026-11-28 |
| `filing_index_0000320193-26-000024.json` | 1,890 | https://www.sec.gov/Archives/edgar/data/320193/000032019326000024/index.json | 2026-11-28 |
| `filing_index_0000320193-26-000026.json` | 10,411 | https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/index.json | 2026-11-28 |
| `filing_index_0000948708-25-000018.json` | 562 | https://www.sec.gov/Archives/edgar/data/948708/000094870825000018/index.json | 2026-11-28 |
| `filing_index_0000950170-24-127842.json` | 11,711 | https://www.sec.gov/Archives/edgar/data/730272/000095017024127842/index.json | 2026-11-28 |
| `filing_index_0001062993-25-015444.json` | 652 | https://www.sec.gov/Archives/edgar/data/1763588/000106299325015444/index.json | 2026-11-28 |
| `filing_index_0001069183-25-000074.json` | 1,782 | https://www.sec.gov/Archives/edgar/data/1069183/000106918325000074/index.json | 2026-11-28 |
| `filing_index_0001069183-25-000075.json` | 15,164 | https://www.sec.gov/Archives/edgar/data/1069183/000106918325000075/index.json | 2026-11-28 |
| `filing_index_0001193125-16-556520.json` | 873 | https://www.sec.gov/Archives/edgar/data/320193/000119312516556520/index.json | 2026-11-28 |
| `filing_index_0001193125-24-221406.json` | 2,625 | https://www.sec.gov/Archives/edgar/data/730272/000119312524221406/index.json | 2026-11-28 |
| `filing_index_0001956091-25-000005.json` | 563 | https://www.sec.gov/Archives/edgar/data/1956091/000195609125000005/index.json | 2026-11-28 |

### Company facts

| Fixture | Bytes | Source | Recorded |
|---|---:|---|---|
| `companyfacts_CIK0002098707.json` | 44,092 | https://data.sec.gov/api/xbrl/companyfacts/CIK0002098707.json | 2026-11-28 |

### Company concept

| Fixture | Bytes | Source | Recorded |
|---|---:|---|---|
| `companyconcept_CIK0000007084_RevenueFromContractWithCustomerExcludingAssessedTax.json` | 15,847 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000007084/us-gaap/RevenueFromContractWithCustomerExcludingAssessedTax.json | 2026-11-28 |
| `companyconcept_CIK0000007084_RevenueFromContractWithCustomerIncludingAssessedTax.json` | 0 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000007084/us-gaap/RevenueFromContractWithCustomerIncludingAssessedTax.json | 2026-11-28 |
| `companyconcept_CIK0000007084_Revenues.json` | 54,216 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000007084/us-gaap/Revenues.json | 2026-11-28 |
| `companyconcept_CIK0000007084_SalesRevenueNet.json` | 0 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000007084/us-gaap/SalesRevenueNet.json | 2026-11-28 |
| `companyconcept_CIK0000320193_Assets.json` | 20,242 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/Assets.json | 2026-11-28 |
| `companyconcept_CIK0000320193_EarningsPerShareBasic.json` | 48,974 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/EarningsPerShareBasic.json | 2026-11-28 |
| `companyconcept_CIK0000320193_NetCashProvidedByUsedInOperatingActivities.json` | 20,933 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/NetCashProvidedByUsedInOperatingActivities.json | 2026-11-28 |
| `companyconcept_CIK0000320193_RevenueFromContractWithCustomerExcludingAssessedTax.json` | 18,811 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/RevenueFromContractWithCustomerExcludingAssessedTax.json | 2026-11-28 |
| `companyconcept_CIK0000320193_RevenueFromContractWithCustomerIncludingAssessedTax.json` | 0 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/RevenueFromContractWithCustomerIncludingAssessedTax.json | 2026-11-28 |
| `companyconcept_CIK0000320193_Revenues.json` | 2,252 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/Revenues.json | 2026-11-28 |
| `companyconcept_CIK0000320193_SalesRevenueNet.json` | 31,766 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/SalesRevenueNet.json | 2026-11-28 |
| `companyconcept_CIK0000730272_RevenueFromContractWithCustomerExcludingAssessedTax.json` | 0 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000730272/us-gaap/RevenueFromContractWithCustomerExcludingAssessedTax.json | 2026-11-28 |
| `companyconcept_CIK0000730272_RevenueFromContractWithCustomerIncludingAssessedTax.json` | 23,866 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000730272/us-gaap/RevenueFromContractWithCustomerIncludingAssessedTax.json | 2026-11-28 |
| `companyconcept_CIK0000730272_Revenues.json` | 19,631 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000730272/us-gaap/Revenues.json | 2026-11-28 |
| `companyconcept_CIK0000730272_SalesRevenueNet.json` | 0 | https://data.sec.gov/api/xbrl/companyconcept/CIK0000730272/us-gaap/SalesRevenueNet.json | 2026-11-28 |
| `companyconcept_CIK0001069183_LiabilitiesCurrent.json` | 18,147 | https://data.sec.gov/api/xbrl/companyconcept/CIK0001069183/us-gaap/LiabilitiesCurrent.json | 2026-11-28 |
| `companyconcept_CIK0001069183_RevenueFromContractWithCustomerExcludingAssessedTax.json` | 23,340 | https://data.sec.gov/api/xbrl/companyconcept/CIK0001069183/us-gaap/RevenueFromContractWithCustomerExcludingAssessedTax.json | 2026-11-28 |
| `companyconcept_CIK0001069183_RevenueFromContractWithCustomerIncludingAssessedTax.json` | 0 | https://data.sec.gov/api/xbrl/companyconcept/CIK0001069183/us-gaap/RevenueFromContractWithCustomerIncludingAssessedTax.json | 2026-11-28 |
| `companyconcept_CIK0001069183_Revenues.json` | 0 | https://data.sec.gov/api/xbrl/companyconcept/CIK0001069183/us-gaap/Revenues.json | 2026-11-28 |
| `companyconcept_CIK0001069183_SalesRevenueNet.json` | 12,865 | https://data.sec.gov/api/xbrl/companyconcept/CIK0001069183/us-gaap/SalesRevenueNet.json | 2026-11-28 |

### Frames

| Fixture | Bytes | Source | Recorded |
|---|---:|---|---|
| `frames_IncomeLossFromDiscontinuedOperationsNetOfTaxPerBasicShare_USD-per-shares_CY2023.json` | 75,089 | https://data.sec.gov/api/xbrl/frames/us-gaap/IncomeLossFromDiscontinuedOperationsNetOfTaxPerBasicShare/USD-per-shares/CY2023.json | 2026-11-28 |
| `frames_InventoryLIFOReserve_USD_CY2023Q4I.json` | 14,058 | https://data.sec.gov/api/xbrl/frames/us-gaap/InventoryLIFOReserve/USD/CY2023Q4I.json | 2026-11-28 |
| `frames_ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost_USD_CY2023.json` | 7,011 | https://data.sec.gov/api/xbrl/frames/us-gaap/ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost/USD/CY2023.json | 2026-11-28 |
| `frames_Revenues_USD_CY2023Q4.json` | 78,081 | https://data.sec.gov/api/xbrl/frames/us-gaap/Revenues/USD/CY2023Q4.json | 2026-11-28 |

### Full-text search

| Fixture | Bytes | Source | Recorded |
|---|---:|---|---|
| `fts_item402_8k_2024q1.json` | 41,936 | https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&forms=8-K&dateRange=custom&startdt=2024-01-01&enddt=2024-03-31 | 2026-11-28 |
| `fts_item402_8k_startdt_only.json` | 59,600 | https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&forms=8-K&startdt=2024-01-01 | 2026-11-28 |
| `fts_item402_ciks_padded.json` | 1,717 | https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&forms=8-K,10-K&ciks=0000730272 | 2026-11-28 |
| `fts_item402_ciks_unpadded.json` | 1,023 | https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&forms=8-K,10-K&ciks=730272 | 2026-11-28 |
| `fts_item402_forms_or.json` | 8,754 | https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&ciks=0001131903&forms=8-K,S-1 | 2026-11-28 |

### Documents

| Fixture | Bytes | Source | Recorded |
|---|---:|---|---|
| `doc_0000007084-24-000034_adm-20241104.htm` | 35,007 | https://www.sec.gov/Archives/edgar/data/7084/000000708424000034/adm-20241104.htm | 2026-11-28 |
| `doc_0000320193-26-000024_a8-kex991q4202609262026.htm` | 172,152 | https://www.sec.gov/Archives/edgar/data/320193/000032019326000024/a8-kex991q4202609262026.htm | 2026-11-28 |
| `doc_0000320193-26-000024_aapl-20261102.htm` | 38,330 | https://www.sec.gov/Archives/edgar/data/320193/000032019326000024/aapl-20261102.htm | 2026-11-28 |
| `doc_0000320193-26-000026_aapl-20260926.htm` | 1,650,119 | https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm | 2026-11-28 |
| `doc_0001069183-25-000074_axon-20250501.htm` | 38,591 | https://www.sec.gov/Archives/edgar/data/1069183/000106918325000074/axon-20250501.htm | 2026-11-28 |
| `doc_0001069183-25-000074_axon-20250507xex991.htm` | 425,734 | https://www.sec.gov/Archives/edgar/data/1069183/000106918325000074/axon-20250507xex991.htm | 2026-11-28 |
| `doc_0001193125-16-556520_d325078d8k.htm` | 14,944 | https://www.sec.gov/Archives/edgar/data/320193/000119312516556520/d325078d8k.htm | 2026-11-28 |
| `doc_0001193125-16-556520_d325078dex991.htm` | 99,884 | https://www.sec.gov/Archives/edgar/data/320193/000119312516556520/d325078dex991.htm | 2026-11-28 |
| `doc_0001193125-24-221406_d886256d8k.htm` | 40,907 | https://www.sec.gov/Archives/edgar/data/730272/000119312524221406/d886256d8k.htm | 2026-11-28 |

| `doc_0001069183-25-000019_axon-20241231.htm` | 3,325,691 | https://www.sec.gov/Archives/edgar/data/1069183/000106918325000019/axon-20241231.htm | 2026-11-28 |
| `doc_0001069183-25-000075_axon-20241231.htm` | 3,471,575 | https://www.sec.gov/Archives/edgar/data/1069183/000106918325000075/axon-20241231.htm | 2026-11-28 |
| `doc_0001628280-26-011360_axon-20251231.htm` | 2,670,031 | https://www.sec.gov/Archives/edgar/data/1069183/000162828026011360/axon-20251231.htm | 2026-11-28 |

### Offerings (Form D / C)

| Fixture | Bytes | Source | Recorded |
|---|---:|---|---|
| `formc_0001062993-25-015444_primary_doc.xml` | 10,140 | https://www.sec.gov/Archives/edgar/data/1763588/000106299325015444/primary_doc.xml | 2026-11-28 |
| `formd_0000948708-25-000018_primary_doc.xml` | 11,504 | https://www.sec.gov/Archives/edgar/data/948708/000094870825000018/primary_doc.xml | 2026-11-28 |
| `formd_0001956091-25-000005_primary_doc.xml` | 6,642 | https://www.sec.gov/Archives/edgar/data/1956091/000195609125000005/primary_doc.xml | 2026-11-28 |

Total: 65 fixtures, 6,111,084 bytes.
