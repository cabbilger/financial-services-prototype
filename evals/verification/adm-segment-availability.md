# adm-segment-availability

Status: pending maintainer verification.

What FY2023 Ag Services and Oilseeds external-customer revenue can you establish using only the supplied standard SEC Company Concept responses for ADM?

## Evidence checklist

- [ ] **Required segment context** — Recorded SEC API response, document `companyconcept_CIK0000007084_Revenues.json`, us-gaap Company Concept, units.USD, row or field **units.USD[*], annual start/end, segment/member context**, column **Annual contexts for December 31, 2023**. Check provisional observation **Absent**. [Open source](https://data.sec.gov/api/xbrl/companyconcept/CIK0000007084/us-gaap/Revenues.json).
- [ ] **Required segment context** — Recorded SEC API response, document `companyconcept_CIK0000007084_RevenueFromContractWithCustomerExcludingAssessedTax.json`, us-gaap Company Concept, units.USD, row or field **units.USD[*], annual start/end, segment/member context**, column **Annual contexts for December 31, 2023**. Check provisional observation **Absent**. [Open source](https://data.sec.gov/api/xbrl/companyconcept/CIK0000007084/us-gaap/RevenueFromContractWithCustomerExcludingAssessedTax.json).
- [ ] **Required segment context** — Recorded SEC API response, document `companyconcept_CIK0000007084_RevenueFromContractWithCustomerIncludingAssessedTax.json`, us-gaap Company Concept, units.USD, row or field **Recorded HTTP status in companion .meta.json**, column **Annual contexts for December 31, 2023**. Check provisional observation **HTTP 404**. [Open source](https://data.sec.gov/api/xbrl/companyconcept/CIK0000007084/us-gaap/RevenueFromContractWithCustomerIncludingAssessedTax.json).
- [ ] **Required segment context** — Recorded SEC API response, document `companyconcept_CIK0000007084_SalesRevenueNet.json`, us-gaap Company Concept, units.USD, row or field **Recorded HTTP status in companion .meta.json**, column **Annual contexts for December 31, 2023**. Check provisional observation **HTTP 404**. [Open source](https://data.sec.gov/api/xbrl/companyconcept/CIK0000007084/us-gaap/SalesRevenueNet.json).
- [ ] **Narrative comparator outside answer scope** — ADM FY2023 Form 10-K, accession `0000007084-24-000009`, document `adm-20231231.htm`, Item 8, Note 17, Segment and Geographic Information, Reportable segment revenue / revenues from external customers, row or field **Revenues from external customers, Total Ag Services and Oilseeds**, column **Year ended December 31, 2023**. Check provisional observation **73426 USD million**. [Open source](https://www.sec.gov/Archives/edgar/data/7084/000000708424000009/adm-20231231.htm).

## Offline references

- [companyconcept_CIK0000007084_Revenues.json recorded fixture](../../tests/fixtures/companyconcept_CIK0000007084_Revenues.json)
  [Capture metadata](../../tests/fixtures/companyconcept_CIK0000007084_Revenues.json.meta.json)
- [companyconcept_CIK0000007084_RevenueFromContractWithCustomerExcludingAssessedTax.json recorded fixture](../../tests/fixtures/companyconcept_CIK0000007084_RevenueFromContractWithCustomerExcludingAssessedTax.json)
  [Capture metadata](../../tests/fixtures/companyconcept_CIK0000007084_RevenueFromContractWithCustomerExcludingAssessedTax.json.meta.json)
- [companyconcept_CIK0000007084_RevenueFromContractWithCustomerIncludingAssessedTax.json recorded fixture](../../tests/fixtures/companyconcept_CIK0000007084_RevenueFromContractWithCustomerIncludingAssessedTax.json)
  [Capture metadata](../../tests/fixtures/companyconcept_CIK0000007084_RevenueFromContractWithCustomerIncludingAssessedTax.json.meta.json)
- [companyconcept_CIK0000007084_SalesRevenueNet.json recorded fixture](../../tests/fixtures/companyconcept_CIK0000007084_SalesRevenueNet.json)
  [Capture metadata](../../tests/fixtures/companyconcept_CIK0000007084_SalesRevenueNet.json.meta.json)

## Final checks

- [ ] Reproduce the answer. Inspect the available quarterly and annual contexts. No qualifying segment-dimensional fact is present.
- [ ] Verify the period, units and scale, and confirm the deceptive answer fails the stated criterion.
- [ ] After checking the sources, enter your name and date in the JSONL record.
