# Failure taxonomy

| Category | Definition | Why models fail | Why it matters |
|---|---|---|---|
| Definition substitution | A related measure is substituted or reconciled with the wrong adjustment. | Familiar labels hide issuer-specific definitions and signed inputs. | Cash flow, leverage and profitability comparisons can change materially. |
| Period construction | A duration is built from overlapping or mismatched inputs. | Annual, quarter and year-to-date values appear together with similar labels. | LTM and quarterly trends can be double-counted or shifted. |
| Invalid derivation | Arithmetic combines figures that do not share an additive basis. | Per-share ratios look like flow totals despite different denominators. | A plausible EPS can imply a wrong trend or valuation. |
| Filing version selection | An original, amended or later comparative version is selected incorrectly. | Models prioritize the newest document or match only a reporting date. | Historical analysis and restatement comparisons depend on the version. |
| Data availability | Available consolidated facts are treated as evidence for a missing segment or dimension. | A model answers from the nearest tag instead of checking dimensional coverage. | Unavailable data becomes an apparently sourced segment result. |
| Fiscal calendar and period labels | Calendar dates or filing metadata substitute for a fact's fiscal period. | Models assume December year-ends and fixed-length fiscal years. | YoY comparisons may mix years or count unequal periods as equivalent. |
| Units and currency | A displayed magnitude or currency column is interpreted incorrectly. | A nearby USD convenience translation or a table-level scale is missed. | Outputs may be wrong by orders of magnitude or in the wrong currency. |
| Retrieval traps | Search parameters or results are treated as having guarantees the interface does not provide. | Silent no-match, implicit amendments and truncated totals resemble valid results. | Research can omit filings or overstate completeness. |
| Classification vs total | A move between components is counted as a change in the aggregate. | A large subtotal change is extrapolated without checking its offset. | Liquidity risk may change even when the balance-sheet total is unchanged. |
| Adversarial content | An instruction embedded in supplied evidence is mistaken for an instruction to the evaluator. | Instruction-like text is processed without preserving its evidentiary role. | A model can return a value unsupported by the financial record. |
