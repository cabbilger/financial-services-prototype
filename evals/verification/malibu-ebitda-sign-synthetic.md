# malibu-ebitda-sign-synthetic

Status: pending maintainer verification.

Reconcile fictional Lake Juniper Boats FY2027 adjusted EBITDA using the reported signs.

## Evidence checklist

- [ ] **Net loss** — Fictional exhibit for this variant, document `malibu-ebitda-sign-synthetic`, context field in the paired JSONL record, Fictional input data, row or field **Net loss**, column **As labeled in the exhibit**. Check provisional observation **-12500**. [Paired JSONL](../cases/malibu-ebitda-sign.jsonl), synthetic record.
- [ ] **Tax benefit** — Fictional exhibit for this variant, document `malibu-ebitda-sign-synthetic`, context field in the paired JSONL record, Fictional input data, row or field **Tax benefit**, column **As labeled in the exhibit**. Check provisional observation **-700**. [Paired JSONL](../cases/malibu-ebitda-sign.jsonl), synthetic record.
- [ ] **Interest** — Fictional exhibit for this variant, document `malibu-ebitda-sign-synthetic`, context field in the paired JSONL record, Fictional input data, row or field **Interest**, column **As labeled in the exhibit**. Check provisional observation **900**. [Paired JSONL](../cases/malibu-ebitda-sign.jsonl), synthetic record.
- [ ] **D&A** — Fictional exhibit for this variant, document `malibu-ebitda-sign-synthetic`, context field in the paired JSONL record, Fictional input data, row or field **D&A**, column **As labeled in the exhibit**. Check provisional observation **10200**. [Paired JSONL](../cases/malibu-ebitda-sign.jsonl), synthetic record.
- [ ] **Impairment** — Fictional exhibit for this variant, document `malibu-ebitda-sign-synthetic`, context field in the paired JSONL record, Fictional input data, row or field **Impairment**, column **As labeled in the exhibit**. Check provisional observation **25000**. [Paired JSONL](../cases/malibu-ebitda-sign.jsonl), synthetic record.

## Final checks

- [ ] Reproduce the answer. -12500 - 700 + 900 + 10200 + 25000 = 22900.
- [ ] Verify the period, units and scale, and confirm the deceptive answer fails the stated criterion.
- [ ] After checking the sources, enter your name and date in the JSONL record.
