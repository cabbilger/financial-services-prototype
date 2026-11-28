# Finance Eval Workbench — SPEC

## Project overview
An auditable financial-diligence and evaluation workbench built on SEC EDGAR data:
- an agent that retrieves and computes from EDGAR with a full, replayable trace,
- outputs in which every figure links to its source,
- a set of finance evaluation cases with deterministic and model-based graders.

Cost target: near zero. The public site will replay recorded runs; live model calls run only behind an owner-controlled switch. No paid services unless explicitly approved.

Later phases (not in scope now): eval pack, agent loop and trace viewer, workflow UI, adversarial mode and judges, metrics dashboard, deployment.

---

## Phase 1A — Scaffolding (BUILD NOW)
Goal: a clean, tested foundation for the EDGAR library, with the compliance and reliability layer complete and one command working end to end. Feature build-out happens afterwards, outside this task.

### Stack
- Python 3.12, managed with `uv`; `src/` layout, package name `edgar_core`
- Runtime: `httpx`, `pydantic`, `duckdb`, `typer`, `lxml`, `selectolax`
- Dev: `pytest`, `hypothesis`, `ruff` (lint + format), `pyright` (strict)
- Ask before adding any other dependency.

### Repository layout
```
src/edgar_core/
  config.py        # settings from environment
  http.py          # compliant HTTP client (see below)
  cache.py         # on-disk HTTP cache
  ratelimit.py     # global rate limiter
  urls.py          # URL builders and identifier normalization
  provenance.py    # Provenance model and Result/NotFound types
  models/          # pydantic models for EDGAR responses (minimal for now)
  tools/           # agent tool signatures (stubs, see below)
  ledger/          # DuckDB schema and connection helpers
  cli.py           # Typer CLI
tests/
  unit/            # fast tests, no network
  fixtures/        # recorded EDGAR responses used by tests
  golden/          # golden_values.yaml (template only)
  live/            # live smoke tests, skipped unless explicitly enabled
docs/
.github/workflows/ci.yml
```

### 1. Configuration
- `SEC_USER_AGENT` environment variable is required (format: "AppName contact@email"). If missing or malformed (no space or no "@"), every network call fails with a clear error. Never hard-code a contact.
- Other settings with defaults: cache directory, cache freshness (seconds), rate limit (requests per second, default 8), offline mode (default off), log file path.

### 2. HTTP client (`http.py`) — complete in this phase
- Sends the declared User-Agent and `Accept-Encoding: gzip, deflate` on every request.
- Global rate limiter shared across all requests in the process: default 8 requests per second (below the SEC's 10).
- Retries with exponential backoff and jitter on 429 and 5xx, with a maximum retry count; no retries on 4xx other than 429. Honor `Retry-After` when present.
- On-disk cache keyed by URL; stores body, status, ETag and Last-Modified; conditional requests (`If-None-Match` / `If-Modified-Since`) when stale; configurable freshness.
- Offline mode: serve only from cache; a cache miss is an explicit error.
- Logs every request as one JSON line: timestamp, URL, status, cache (hit/miss/revalidated), attempt count, duration in ms.
- Tests use `httpx.MockTransport`: User-Agent enforcement, rate limiting (deterministic clock), backoff on 429/503, no retry on 404, Retry-After, cache hit, conditional revalidation (304), offline miss.

### 3. URL builders and identifiers (`urls.py`) — complete in this phase
- CIK normalization: accepts int or string with or without leading zeros; produces the 10-digit zero-padded form for data.sec.gov and the unpadded form for Archives paths.
- Accession normalization: accepts with or without dashes; stores the dashed form (`##########-##-######`); produces the undashed form for Archives paths. Rejects malformed input.
- Builders for: ticker map (`https://www.sec.gov/files/company_tickers.json`, `company_tickers_exchange.json`); submissions (`https://data.sec.gov/submissions/CIK##########.json` and additional submission files); companyfacts; companyconcept (`/api/xbrl/companyconcept/CIK##########/{taxonomy}/{tag}.json`); frames (`/api/xbrl/frames/{taxonomy}/{tag}/{unit}/{period}.json`, validating period formats such as `CY2024`, `CY2024Q4`, `CY2024Q4I`); filing archive directory and `index.json`; full-text search (`https://efts.sec.gov/LATEST/search-index`).
- Property-based tests (hypothesis) for normalization round-trips.

### 4. Provenance and results (`provenance.py`) — complete in this phase
- `Provenance`: url, retrieved_at, cik, accession (optional), form (optional), filed (optional), plus optional XBRL fields: taxonomy, tag, unit, period_start, period_end, frame.
- `Result[T]`: value plus a list of Provenance.
- `NotFound`: reason plus the URLs consulted. Tools return `Result` or `NotFound`, never a silent default.

### 5. Models (`models/`) — minimal in this phase
Pydantic models tolerant of unknown fields for: ticker map entries, submissions (company profile, `filings.recent` columns, `filings.files` list), companyfacts (taxonomy → tag → units → list of facts with `start`, `end`, `val`, `accn`, `fy`, `fp`, `form`, `filed`, `frame`), filing `index.json`. Test them against recorded fixtures.

### 6. Agent tool interface (`tools/`) — signatures and docstrings only
Define typed signatures, pydantic input and output models, and model-facing docstrings for these tools. Bodies raise `NotImplementedError`, except `resolve_entity`, which is fully implemented.
1. `resolve_entity(query)` — ticker or name → CIK, name, tickers, exchange; ranked candidates when ambiguous. **Implement fully.**
2. `list_filings(cik, forms=None, start=None, end=None)`
3. `get_filing(cik, accession)`
4. `get_document_text(url, section=None)`
5. `search_full_text(query, forms=None, start=None, end=None, cik=None)`
6. `get_fact_series(cik, item_or_tag, unit, period_type)`
7. `get_frame(tag, unit, period)`
8. `get_offering(cik, accession)` — Form D / Form C
9. `query_ledger(sql)` — read-only

### 7. DuckDB ledger (`ledger/`) — schema only
Create-schema function and migration-free DDL for tables `companies`, `filings`, `facts` (one row per fact occurrence, with all provenance columns), `documents`, and a view `facts_dedup` (placeholder definition, documented as to be finalized). A read-only connection helper.

### 8. CLI (`cli.py`)
- `edgar resolve <query> [--json]` works end to end.
- `edgar record-fixture <url> <name>`: fetches a URL live (with compliance) and saves it to `tests/fixtures/` for use in tests. Manual use only.
- `edgar ledger init`: creates the DuckDB schema.
- Stubs that print "not implemented yet" for: `filings`, `facts`, `frame`, `doc`, `search`, `offering`, `load`, `sql`.

### 9. Tests and CI
- `uv run pytest` runs unit tests only; no network.
- `tests/live/` smoke tests run only when `EDGAR_LIVE_TESTS=1`; they hit the ticker map, one submissions file and one companyfacts file.
- `tests/golden/golden_values.yaml`: a commented template with the fields `company`, `cik`, `item`, `tag`, `unit`, `period_start`, `period_end`, `expected_value`, `source_document_url`, `page_or_section`, `verified_by`, `verified_on`. **Leave values empty.** A test loader that skips when no values are present.
- GitHub Actions CI on push and pull request: `ruff check`, `ruff format --check`, `pyright`, `pytest`. No SEC calls in CI.

### 10. Docs
- `README.md`: setup (uv, `SEC_USER_AGENT`), commands, offline mode, how to record fixtures, how to run live tests.
- `docs/architecture.md`: the layers above and how a request flows through rate limiter, cache and client.

### Phase 1A done means
- `uv run pytest`, `ruff`, `pyright` and CI all pass.
- `edgar resolve AAPL` returns Apple's CIK with provenance, live and in offline mode after one live run.
- Every item in sections 2–4 has tests.
- Nothing beyond scaffolding is implemented. Stop and report.

---

## Phase 1B — Build-out (LATER, NOT NOW)
Implemented after scaffolding review. Recorded here so the scaffolding anticipates it.

### Tool behavior to come
- `list_filings` merges `filings.recent` with all additional submission files (the recent list is truncated).
- `get_document_text` converts HTML to text with optional section extraction (10-K/10-Q items, 8-K items) and returns character offsets for citation.
- `get_fact_series` applies the data rules below and records which tag was used.
- `get_offering` parses Form D and Form C primary XML documents.

### EDGAR data rules the library must handle
1. `fy`/`fp` on a fact describe the filing, not the fact's period; period identity comes from `start`/`end`/`frame`.
2. The same fact repeats across filings (comparatives); de-duplicate by taxonomy, tag, unit, start and end; default to the latest filed value and keep full history.
3. Amendments and restatements change prior values; expose "first reported" and "last reported".
4. Duration (income statement, cash flow) versus instant (balance sheet) must not be mixed.
5. 10-Q cash-flow facts are typically year-to-date; single-quarter and derived Q4 values must be explicit and labeled as derived.
6. Fiscal years may not match calendar years, including 52/53-week years; frames are calendar-aligned.
7. Never combine values across units (USD, shares, USD/shares, pure).
8. Document the sign convention of every tag used in a calculation.
9. The same economic item may use different tags across companies and years; resolve via an explicit, documented candidate list.
10. Company extension tags have no cross-company meaning.
11. Dimensional (segment) facts are not in companyfacts; say so rather than guess.
12. Submissions history is split across files; merge it.
13. Normalize accession numbers; store the dashed form.
14. Non-GAAP figures are not in XBRL statements; they come from documents (e.g., earnings-release exhibits) and must be labeled non-GAAP.

### Golden values
Hand-verified against filing documents by the maintainer and entered in `golden_values.yaml`. Never generated by the coding agent.
