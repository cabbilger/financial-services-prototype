# CLAUDE.md

## Project
Finance Eval Workbench. **`docs/specs/release-ai-lab-ready.md` is the current source of truth**: follow its "Order and stop points" and stop where it says to. `SPEC.md` remains the reference for the EDGAR engine (`edgar_core`) and its data rules. If a request conflicts with the release spec, say so before building.

## Rules
1. **SEC fair access:** every request uses the `SEC_USER_AGENT` environment variable; refuse to make network calls without it. Global rate limit of 8 requests per second. Backoff on 429 and 5xx; honor Retry-After.
2. **No paid services unless I approve a specific run with a spend cap.** Model calls only from `evals/runner/`, Gemini free tier by default, public data only, never from either website.
3. **Provenance on everything:** returned values carry their URL and, where applicable, CIK, accession, and XBRL taxonomy, tag, unit and period.
4. **No silent fallbacks:** return `NotFound` with a reason rather than a guess.
5. **Tests never call the network.** Use recorded fixtures and `httpx.MockTransport`. Live tests run only with `EDGAR_LIVE_TESTS=1`.
6. **Golden values are entered by the maintainer only.** Never fill in `golden_values.yaml`.
7. **Public data only.**
8. When unsure how EDGAR behaves, say so and verify against a recorded real response instead of assuming.
9. **Pre-approved dependencies** are those named in `SPEC.md`, `docs/specs/release-ai-lab-ready.md`, or `docs/dependencies.md`. Ask before adding anything else, and record each approval in `docs/dependencies.md` with date, purpose and dev/runtime.

## Workflow
- Show the plan (file layout and build order) before writing code.
- After each step run `uv run ruff check`, `uv run pyright` and `uv run pytest`, and report results.
- Small commits with clear messages. `main` is protected: work on a branch and open a pull request after each step; never push to `main` directly. Squash-merge only when the maintainer says so.
- At each stop point in the release spec, stop and report: what was built, test results, and any open questions.
