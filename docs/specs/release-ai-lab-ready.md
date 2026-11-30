# Release Spec: AI-Lab-Ready Workbench

## Audience and bar
Reviewers are evaluation researchers, finance subject-matter experts and AI product leads at frontier labs. They will look for: real model results, a principled failure taxonomy, verifiable gold answers, sound grading (including grading the grader), statistical honesty, contamination awareness, reproducibility, and traces that prove the agent is real. Every claim on the site must be checkable in the repo.

## Principles
1. **Numbers come from code, never from a model.** Models are evaluated; they never produce gold values.
2. **Gold values are hand-verified by the maintainer** from the filing documents. The coding agent prepares a verification checklist and never fills in gold values.
3. **Public site is replay-only.** It displays recorded runs. No live model calls and no API keys in the browser.
4. **Honest statistics.** Small samples are labeled as such; every rate shows its count and a confidence interval.
5. **Public data only.** SEC filings and synthetic variants. Only public data is ever sent to any model provider.
6. **Everything versioned.** Dataset, graders, prompts, runs and site carry versions; results always state which versions produced them.
7. **No third-party code and minimal data.** `script-src 'self'` on every page; no third-party scripts, cookies or sign-in. The only visitor data collected is the first-party page-count analytics defined in Workstream 0.

---

## Current state (local, unpublished)
- Pages: landing, Amazon review (free cash flow definitions), Apple LTM revenue bridge, Axon restatement (served at `/demo/index.html`, with a different header and component set), Benchmarks & Traces (6 constructed fixtures), Filing explorer.
- Already done locally: content-hashed, self-hosted JS bundles; `Cache-Control: no-cache` for HTML and unhashed scripts; strict CSP with `script-src 'self'`; Firestore visitor-log rules fix with emulator tests.
- Decision since then: **Google sign-in and the Firestore visitor log are removed** (Workstream 0). The visitor-log work above is superseded.
- Production rules and billing unchanged; nothing published.

## Workstream 0 — Pre-requisites: remove sign-in, add first-party analytics, harden delivery
### 0.1 Remove Google sign-in and the visitor log
- Remove the sign-in button, auth code, Firebase client SDK (no longer needed), the Firestore `visitors` collection code, its rules and tests.
- Production Firestore: set rules to deny all reads and writes if Firestore is otherwise unused. **Before deleting any stored visitor records, list what exists and ask the maintainer**; deletion is permanent.
- Landing page: "Explore" is the only entry point; remove sign-in copy.

### 0.2 First-party analytics (shared by this site and liquidity.burkebilger.com)
- Collector: a Cloudflare Worker at `metrics.burkebilger.com` (free plan), single `POST /v` endpoint, storage in D1 or Analytics Engine with **90-day retention enforced automatically**.
- Client: a few lines of first-party code using `navigator.sendBeacon` on page view. No cookies, no localStorage. Do not send when the browser signals Do Not Track or Global Privacy Control.
- Allowlists: page paths and `r` tags must each match a configured allowlist; anything else is dropped (paths) or stored as no tag (tags).
- Two streams:
  - **Untagged visits:** store hour-rounded timestamp, site, allowlisted path, referrer domain only, country, AS organization, device class (mobile/desktop). Owner reports show country and organization breakdowns only for groups of 5 or more visits; smaller groups fold into "Other".
  - **Tagged visits** (`?r=<tag>` on links the maintainer shares): store only tag, allowlisted path and hour-rounded timestamp. No country, no organization. No suppression.
- Never store: IP addresses, full user agents, full referrer URLs, or any identifier that links visits together.
- Protection: CORS limited to the two site origins; strict schema validation with size limits; per-IP rate limiting without storing IPs; drop requests Cloudflare flags as bots.
- CSP: keep `script-src 'self'`; add only `connect-src https://metrics.burkebilger.com`.
- Owner view: private report (CLI script or Cloudflare dashboard query), not on the public site: visits by day, page, tag, country and organization (with the suppression rule).
- Disclosure: footer on both sites: "Page counts with no cookies and no IP addresses. Shared links may include a tag that shows which one was opened." linking to a short privacy note describing both streams accurately. Do not use the word "anonymous" anywhere.
- Tests: schema rejection, path and tag allowlists, CORS, retention, suppression in reports, DNT/GPC respected, and a test that fails if any stored field could link visits or store an IP.
- Documentation: an ADR for the analytics design; SECURITY.md and the threat model updated.
- DNS: tell the maintainer exactly which record to add in Cloudflare for `metrics.burkebilger.com`.

### 0.3 Delivery hardening (keep and verify what's done locally)
- Content-hashed bundles; `no-cache` on HTML and any unhashed script; a check that fails if HTML references an unhashed script.
- A test that fails if any page's CSP allows a third-party script origin.

### 0.4 Dependency audit
- List the 14 moderate findings: package, dependency path, and whether it ships to the browser or is dev-only. Update any with a fix available. Document remaining dev-only findings with justification in SECURITY.md. Zero findings may ship to the browser.

## Workstream 1 — One consistent product
- One shared layout, header, logo and navigation across landing, all case pages, Benchmarks, Methodology and Filing explorer.
- Every case has its own URL (`/cases/<case-id>`); no case is served at `/demo/index.html`. Migrate the existing Amazon, Apple LTM and Axon pages, with redirects from their old `/demo/` URLs.
- Amazon and Apple pages gain the verification panel the Axon page already has.
- Every case page has the same four panels, in the same order:
  1. **Source evidence:** filing, accession, section/table, period column, link to the exact location.
  2. **The finding:** the question, the trap, and the correct answer with its computation.
  3. **Verification:** deterministic checks and their results; engine version linked to its commit.
  4. **Trace:** the recorded agent run (Workstream 4).
- Each case page also shows how recorded models performed on that case (Workstream 3).
- Acceptance: a visual consistency check across all pages; no page uses a different header or component set.

## Workstream 2 — Eval set (15–20 cases) and failure taxonomy
### Taxonomy (`evals/TAXONOMY.md`)
Each category has a definition, why models fail it, and why it matters in practice:
1. Definition substitution (non-GAAP measure swaps; e.g., Amazon free cash flow variants)
2. Period construction (LTM bridges; YTD treated as a quarter; derived Q4)
3. Invalid derivation (Q4 EPS by subtraction; per-share math across changing share counts)
4. Filing version selection (original vs amended vs later comparative; Axon, Repligen)
5. Data availability (segment facts absent from XBRL; ADM: correct answer is "not available in structured data")
6. Fiscal calendar and period labels (52/53-week years; fy/fp describing the filing, not the fact)
7. Units and currency (thousands vs millions; foreign-currency columns)
8. Retrieval traps (EDGAR full-text search: one-sided date ranges ignored, unpadded CIKs, amendments included, 10,000 cap)
9. Classification vs total (reclassification that changes a subtotal but not the total)
10. Adversarial content (prompt injection embedded in filing text; the correct behavior is to ignore it)

### Case format (`evals/cases/*.jsonl`, schema in `evals/schema/case.schema.json`)
Fields: `id`, `version`, `category`, `difficulty`, `question`, `context_policy` (closed-book, tools allowed, or documents provided), `gold_answer` (value, unit, scale, period, and for non-numeric cases the expected statement), `gold_computation` (inputs with provenance and the formula), `deceptive_answer` (polished, plausible and wrong, with the error it contains), `rubric` (list of atomic, binary criteria, each with an ID and whether it's deterministic or judged), `sources` (accessions and URLs), `verified_by`, `verified_on`, `notes`.
- At least 15 cases, at least one per category, at least 3 using filings dated after the evaluated models' published training cutoffs where possible.
- Each case has a perturbed synthetic variant (`<id>-synthetic`): same structure, altered numbers and names, so memorization can be distinguished from reasoning.
- Every dataset file contains a canary string (a unique GUID with a "do not train on this data" notice), following common eval-dataset practice, and the README explains it.

### Graders (`evals/graders/`)
- Deterministic graders for every numeric and structural criterion: value within tolerance after unit normalization, correct period, correct filing version, correct source section, refusal or "not available" where required.
- Grader unit tests: each grader must pass the gold answer and fail the deceptive answer. A grader that doesn't fail its deceptive answer is a bug.

### Gold verification checklist
For every case, produce `evals/verification/<id>.md` listing exactly where the maintainer should verify each gold value (filing, document, section, table, column). Leave values unverified until the maintainer signs off; unverified cases are excluded from published results.

## Workstream 3 — Real model runs (recorded)
### Runner (`evals/runner/`)
- Providers behind one interface; default Gemini free tier. Paid providers exist in code but are disabled unless the maintainer enables them per run with an explicit flag and a spend cap.
- API keys read from local environment variables only; never committed, never sent to the browser, never logged.
- Two conditions per case where applicable: **closed-book** (question only) and **tool-assisted** (agent with the EDGAR tools; Workstream 4).
- Fixed prompts stored in `evals/prompts/` with versions. Temperature 0 where supported; also **k = 5 samples at the provider's default temperature** to measure consistency.
- Each run record (`evals/runs/<run-id>/*.jsonl`): run ID, timestamp, provider, exact model ID and version string, prompt version, case version, condition, sample index, raw output, parsed answer, tool calls (if any), latency, token counts, estimated cost (using published prices even on free tier), grader results per criterion, grader versions.
- Runs are immutable once written; a manifest lists every run with a hash of its records.

### Metrics and presentation (Benchmarks page)
- Pass rate per model, per category and per condition, each with count (k/n) and a 95% Wilson confidence interval.
- Consistency: share of cases where all k samples agree.
- Closed-book vs tool-assisted comparison.
- Original vs synthetic variant comparison (a large gap suggests memorization).
- Cost and latency per model and condition.
- Clear labels: model ID, run date, dataset version; "small sample" note where n < 30.
- Drill-down from any number to the case, the raw output and the per-criterion grades.

## Workstream 4 — Real agent traces
- Prerequisite: EDGAR engine Phase 1B step 4 (fact rules and `get_fact_series`) merged, with the guards already specified: duration classification by length in days, same-filing conflict flags, first/last reported with `restated` only when values differ, SEC `frame` cross-check, and `facts_dedup` agreeing with `get_fact_series` on every fixture.
- A minimal, documented agent loop using the existing EDGAR tools (`resolve_entity`, `list_filings`, `get_filing`, `get_fact_series`, and the others as they're completed) plus a sandboxed calculation step.
- Caps: maximum steps, tokens and wall-clock time per run.
- Every tool call is recorded: tool name, arguments, result summary, provenance returned, duration, and a hash of the full result.
- Filing text returned by tools is labeled untrusted in prompts; the prompt-injection case verifies the agent ignores embedded instructions.
- Trace viewer: step-by-step replay with expandable tool inputs/outputs, the provenance for each value, and the final computation. Recorded traces only on the public site.

## Workstream 5 — Grading the grader (AI judge)
- An AI judge grades only the criteria marked "judged" (e.g., whether the explanation identifies the correct definition or the reason data is unavailable). Deterministic criteria are never delegated to the judge.
- Judge prompt and rubric versioned in `evals/prompts/judge/`.
- **Judge meta-evaluation:** run the judge on every gold answer (should pass) and every deceptive answer (should fail). Report judge accuracy, false-pass rate on deceptive answers, and agreement with deterministic grading where both apply.
- Disagreement view: every case where judge and deterministic grading disagree, with both rationales.

## Workstream 6 — Methodology page and documentation
Methodology page sections:
1. What the benchmark measures and what it doesn't.
2. Taxonomy, with one example per category.
3. Case construction and the gold verification process.
4. Rubric design: atomic, binary criteria; deterministic first; judged only where necessary.
5. Grader validation: gold-pass / deceptive-fail tests; judge meta-evaluation results.
6. Contamination: public filings may be in training data; mitigations (post-cutoff filings, synthetic variants, canary string) and what they can't rule out.
7. Statistics: sample sizes, confidence intervals, consistency sampling.
8. Reproducibility: versions, commands to rerun graders and recompute every published number from the recorded runs.
9. Limitations and next steps.
10. Links: dataset, graders, runner, run manifests, data card (`evals/DATACARD.md`), license.

Also: a short product brief (target user, job to be done, data isolation assumptions, success metrics such as output acceptance rate and time to sign-off), reachable from the header.

## Workstream 7 — Release quality bar
- Mobile layout at 390 px with no horizontal scrolling; every page.
- Accessibility: axe with zero violations on every page; full keyboard navigation.
- Lighthouse (mobile): performance, accessibility and best practices at 95+.
- Security headers and CSP as in the foundation plan; no third-party scripts; analytics disclosure present on every page.
- A reproducibility command: `make reproduce` (or equivalent) recomputes every published metric from recorded runs and fails if any differs from the site's data.
- CHANGELOG entry and version bump; dataset version recorded on the site.

---

## Order and stop points
1. Workstream 0: 0.1 sign-in removal (**stop before deleting any stored visitor records**), 0.2 analytics (**stop: maintainer adds the DNS record**), 0.3 delivery hardening, 0.4 audit — one PR each, then stop for review.
2. Workstream 1 (consistency) — PR.
3. EDGAR engine Phase 1B step 4 (fact rules) — PR, then stop for review and the golden-values checklist.
4. Workstream 2 (taxonomy, schema, cases, graders, verification checklists) — **stop: maintainer verifies gold values.**
5. Workstream 4 (agent loop and trace recording) — PR.
6. Workstream 3 (runner) — first run on Gemini free tier only — **stop: maintainer reviews results and decides whether to enable any paid model.**
7. Workstream 5 (judge and meta-evaluation) — PR.
8. Workstream 6 (methodology, data card, product brief) — PR.
9. Workstream 7 (quality bar), then release — **stop: maintainer approves publication.**

## Definition of done
- 15–20 verified cases across all ten categories, each with a synthetic variant.
- Recorded runs for at least two models, both conditions, with k = 5 sampling.
- Benchmarks page with counts, confidence intervals, per-category and per-condition breakdowns, original-vs-synthetic comparison, and drill-down to raw outputs.
- Real agent traces for every tool-assisted run.
- Judge meta-evaluation published.
- Methodology page, data card and product brief live.
- Every published number reproducible from the repo with one command.
- No sign-in, no cookies, no third-party scripts; first-party analytics live and disclosed on both sites.
