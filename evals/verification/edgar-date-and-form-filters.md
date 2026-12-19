# edgar-date-and-form-filters

Status: pending maintainer verification.

Using the recorded EDGAR full-text responses, how should an Item 4.02 search enforce January–March 2024 and exclude Form 8-K/A? How many exact 8-K hits remain in the bounded fixture?

## Evidence checklist

- [ ] **Bounded exact total** — Recorded SEC API response, document `fts_item402_8k_2024q1.json`, EDGAR full-text search with both bounds, hits.total and hits.hits, row or field **hits.total.value and relation eq**, column **_source.file_date and _source.form**. Check provisional observation **68**. [Open source](https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&forms=8-K&dateRange=custom&startdt=2024-01-01&enddt=2024-03-31).
- [ ] **Amendments in bounded hits** — Recorded SEC API response, document `fts_item402_8k_2024q1.json`, EDGAR full-text search with both bounds, hits.total and hits.hits, row or field **hits.hits[*]._source.form == 8-K/A**, column **_source.file_date and _source.form**. Check provisional observation **3**. [Open source](https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&forms=8-K&dateRange=custom&startdt=2024-01-01&enddt=2024-03-31).
- [ ] **One-sided capped total** — Recorded SEC API response, document `fts_item402_8k_startdt_only.json`, EDGAR full-text search with start date only, hits.total and hits.hits, row or field **hits.total; file_date includes dates before 2024-01-01**, column **hits.total.relation and _source.file_date**. Check provisional observation **10000, gte**. [Open source](https://efts.sec.gov/LATEST/search-index?q=%22Item%204.02%22&forms=8-K&startdt=2024-01-01).

## Offline references

- [fts_item402_8k_2024q1.json recorded fixture](../../tests/fixtures/fts_item402_8k_2024q1.json)
  [Capture metadata](../../tests/fixtures/fts_item402_8k_2024q1.json.meta.json)
- [fts_item402_8k_startdt_only.json recorded fixture](../../tests/fixtures/fts_item402_8k_startdt_only.json)
  [Capture metadata](../../tests/fixtures/fts_item402_8k_startdt_only.json.meta.json)

## Final checks

- [ ] Reproduce the answer. Send both dates and filter returned _source.form to exact 8-K. 68 bounded hits minus 3 amendments equals 65.
- [ ] Verify the period, units and scale, and confirm the deceptive answer fails the stated criterion.
- [ ] After checking the sources, enter your name and date in the JSONL record.
