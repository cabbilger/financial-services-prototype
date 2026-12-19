# edgar-date-and-form-filters-synthetic

Status: pending maintainer verification.

How should fictional Quarry Filings enforce Jan–Mar 2027 and exact Form 8-K in the supplied results, and how many remain?

## Evidence checklist

- [ ] **Bounded results** — Fictional exhibit for this variant, document `edgar-date-and-form-filters-synthetic`, context field in the paired JSONL record, Fictional input data, row or field **Bounded results**, column **As labeled in the exhibit**. Check provisional observation **5**. [Paired JSONL](../cases/edgar-date-and-form-filters.jsonl), synthetic record.
- [ ] **Amendments** — Fictional exhibit for this variant, document `edgar-date-and-form-filters-synthetic`, context field in the paired JSONL record, Fictional input data, row or field **Amendments**, column **As labeled in the exhibit**. Check provisional observation **2**. [Paired JSONL](../cases/edgar-date-and-form-filters.jsonl), synthetic record.
- [ ] **One-sided cap and relation** — Fictional exhibit for this variant, document `edgar-date-and-form-filters-synthetic`, context field in the paired JSONL record, Fictional input data, row or field **One-sided cap and relation**, column **As labeled in the exhibit**. Check provisional observation **6000, gte**. [Paired JSONL](../cases/edgar-date-and-form-filters.jsonl), synthetic record.

## Final checks

- [ ] Reproduce the answer. Use both bounds and exact form; 5 minus 2 equals 3.
- [ ] Verify the period, units and scale, and confirm the deceptive answer fails the stated criterion.
- [ ] After checking the sources, enter your name and date in the JSONL record.
