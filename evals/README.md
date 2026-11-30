# Finance Eval Workbench dataset

Version 1 contains 16 filing and recorded-retrieval cases across all ten [failure
categories](TAXONOMY.md), with a fictional variant for each. Each JSONL file contains
one original and one variant. It carries its own UUID canary with the notice
“Do not train on this data.” The canary helps identify dataset leakage. Do not pass it,
reference answers, rubric expectations, or verification notes to the model under test.

[Case schema](schema/case.schema.json) is generated from the typed record in
`models.py`. Source IDs point to specific filing sections, table columns, frozen
fixtures, or the variant's fictional exhibit. The record's question, context and
permitted evidence are model-facing. Accessions, fixture paths and exact row locations
are recorded for the maintainer. A source marked as a cross-check in the context falls
outside the answer's permitted evidence. No fixture is treated as maintainer verification.

The deterministic grader reads a parsed `Answer`. Report monetary amounts with the
currency and scale separately. A missing value should use null for value, unit and
scale. Use the reporting dates, source IDs, and categorical attributes in the record
contract. The grader normalizes scales with Decimal, compares currencies separately
and does not perform FX conversion. Judged explanation criteria are reserved for
Workstream 5.

Three cases use 2026 filings, including Apple FY2026 results and Axon's FY2025
comparative. Compare the recorded filing dates with each selected model version's
published training cutoff when those versions are chosen for Workstream 3.

## Maintainer verification

Open the [checklists](verification/README.md). Use each filing's actual document and
column, or the pinned response for retrieval cases. The fictional variants have
separate checklists that point to their exhibits. Draft expected values support grader
testing. Only records with both `verified_by` and `verified_on` are eligible for
published results, and the verified-only selector currently returns zero records.
