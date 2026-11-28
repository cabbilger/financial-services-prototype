# CLAUDE.md

## Project
Finance Eval Workbench. SPEC.md is the source of truth. Current task: **Phase 1A — Scaffolding only.** Do not implement Phase 1B features. If a request conflicts with SPEC.md, say so before building.

## Rules
1. **SEC fair access:** every request uses the `SEC_USER_AGENT` environment variable; refuse to make network calls without it. Global rate limit of 8 requests per second. Backoff on 429 and 5xx; honor Retry-After.
2. **No paid services and no LLM calls.**
3. **Provenance on everything:** returned values carry their URL and, where applicable, CIK, accession, and XBRL taxonomy, tag, unit and period.
4. **No silent fallbacks:** return `NotFound` with a reason rather than a guess.
5. **Tests never call the network.** Use recorded fixtures and `httpx.MockTransport`. Live tests run only with `EDGAR_LIVE_TESTS=1`.
6. **Golden values are entered by the maintainer only.** Never fill in `golden_values.yaml`.
7. **Public data only.**
8. When unsure how EDGAR behaves, say so and verify against a recorded real response instead of assuming.
9. Ask before adding any dependency not listed in SPEC.md.

## Workflow
- Show the plan (file layout and build order) before writing code.
- After each step run `uv run ruff check`, `uv run pyright` and `uv run pytest`, and report results.
- Small commits with clear messages. `main` is protected: work on a branch and open a pull request after each step; never push to `main` directly. Squash-merge only when the maintainer says so.
- When Phase 1A's "done means" is met, stop and report: what was built, test results, and any open questions.
