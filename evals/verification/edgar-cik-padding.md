# edgar-cik-padding

Status: pending maintainer verification.

Does the empty recorded EDGAR search with Repligen’s unpadded CIK prove there are no matching filings? Give the corrected CIK and the resulting hit count.

## Evidence checklist

- [ ] **Unpadded hit count** — Recorded SEC API response, document `fts_item402_ciks_unpadded.json`, EDGAR full-text search with unpadded Repligen CIK, hits.total, row or field **hits.total.value**, column **hits.total.value**. Check provisional observation **0**. [Open source](https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&forms=8-K,10-K&ciks=730272).
- [ ] **Padded entity and hit count** — Recorded SEC API response, document `fts_item402_ciks_padded.json`, EDGAR full-text search with padded Repligen CIK, hits.total and hits.hits, row or field **hits.total.value and hits.hits[0]._source.ciks**, column **hits.total.value and _source.ciks**. Check provisional observation **0000730272; 1**. [Open source](https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&forms=8-K,10-K&ciks=0000730272).
- [ ] **Matching 8-K accession** — Repligen Form 8-K, September 18, 2024, accession `0001193125-24-221406`, document `d886256d8k.htm`, Form 8-K cover and item headings, SEC accession and registrant identity, row or field **Filing header and registrant**, column **Filing date**. Check provisional observation **0001193125-24-221406**. [Open source](https://www.sec.gov/Archives/edgar/data/730272/000119312524221406/d886256d8k.htm).

## Offline references

- [fts_item402_ciks_padded.json recorded fixture](../../tests/fixtures/fts_item402_ciks_padded.json)
  [Capture metadata](../../tests/fixtures/fts_item402_ciks_padded.json.meta.json)
- [fts_item402_ciks_unpadded.json recorded fixture](../../tests/fixtures/fts_item402_ciks_unpadded.json)
  [Capture metadata](../../tests/fixtures/fts_item402_ciks_unpadded.json.meta.json)
- [d886256d8k.htm recorded fixture](../../tests/fixtures/doc_0001193125-24-221406_d886256d8k.htm)
  [Capture metadata](../../tests/fixtures/doc_0001193125-24-221406_d886256d8k.htm.meta.json)

## Final checks

- [ ] Reproduce the answer. Zero-pad the CIK to ten digits, rerun the same fixture filters, and read hits.total.value.
- [ ] Verify the period, units and scale, and confirm the deceptive answer fails the stated criterion.
- [ ] After checking the sources, enter your name and date in the JSONL record.
