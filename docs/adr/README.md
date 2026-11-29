# Architecture Decision Records

One file per significant decision, numbered in order and never renumbered. To change a decision,
add a new ADR that supersedes the old one, and set the old one's status to
`Superseded by ADR-NNNN`. Use [template.md](template.md).

Status values: `Proposed`, `Accepted`, `Superseded by ADR-NNNN`, `Rejected`.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-egress-allowlist.md) | Egress allowlist for all outbound HTTP | Accepted |
| [0003](0003-sandboxed-duckdb-ledger.md) | Sandboxed DuckDB for agent SQL | Accepted |
| [0004](0004-in-browser-computation.md) | Heavy computation runs in the browser | Proposed |
| [0005](0005-replay-by-default.md) | Public site replays recorded runs by default | Proposed |
| [0006](0006-keyless-deploys.md) | Keyless deploys from CI only | Proposed |
| [0007](0007-no-analytics.md) | No analytics, cookies or third-party scripts | Superseded by ADR-0010 |
| [0008](0008-revenue-tag-candidates.md) | Revenue tag candidates and the bank/insurer exclusion | Accepted |
| [0009](0009-fact-deduplication-and-derivation.md) | Fact de-duplication, restatements and derived Q4 | Accepted |
| [0010](0010-first-party-page-counts.md) | First-party page counts | Accepted |
