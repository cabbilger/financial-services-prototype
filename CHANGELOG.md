# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Until 1.0.0, minor versions may include breaking changes.

## [Unreleased]

### Added
- Phase 1B fixtures: full-text search, frames, company concept, restatement filers (Repligen,
  Axon, ADM), bank and insurer submissions, 10-K/8-K documents and Form D/C XML, with tests
  pinning the EDGAR behavior they show and an inventory in `docs/fixtures.md`.
- `urls.normalize_frame_unit`; `full_text_search_url(offset=...)` for paging.
- `list_filings`: full history from every submissions page, de-duplicated by accession,
  newest first, with acceptance time, `is_amendment`/`base_form` and `include_amendments`
  (default true).
- `docs/phase1b-decisions.md`; known EDGAR behaviors in `docs/data-integrity.md`.
- `get_filing`: filing metadata plus every document in the archive directory, each with a
  URL and kind; checks that the accession belongs to the CIK.
- `get_fact_series` and `edgar_core.factrules`: duration classes by day count, first/last
  reported and `restated`, same-filing and revenue-tag conflicts, SEC-frame cross-check,
  derived Q4 (annual minus nine months, fallback Q1–Q3), revenue candidates with the
  bank/insurer exclusion (ADR-0008, ADR-0009).
- `edgar record-fixture --allow-404` records a 404 as evidence.

### Changed
- The `facts_dedup` ledger view is final: it applies the same rules as `get_fact_series`.
- The HTTP cache stores 404 responses as negative entries and replays them, including
  offline. Other errors are still not cached.
- Frames URLs accept `USD/shares` as well as `USD-per-shares` and always emit `USD-per-shares`
  (the only form EDGAR serves).
- Full-text search URLs require both a start and an end date or neither (EDGAR silently ignores
  a one-sided range); spaces are encoded as `%20` and commas kept literal, matching recorded
  requests.

## [0.1.0] - 2026-11-28

### Added
- HTTP client for SEC EDGAR:
  - declared User-Agent required;
  - one process-wide rate limiter (8 requests/s by default, never above 10);
  - retries with exponential backoff and jitter on 429/5xx, honoring `Retry-After`;
  - on-disk cache with ETag/Last-Modified revalidation;
  - offline mode;
  - one JSON log line per request.
- Host allowlist (`www.sec.gov`, `data.sec.gov`, `efts.sec.gov`), https and GET only, checked on
  every redirect hop.
- CIK and accession normalization; URL builders for ticker maps, submissions, companyfacts,
  companyconcept, frames, filing archives and full-text search.
- `Provenance`, `Result[T]` and `NotFound` result types.
- Pydantic models for ticker maps, submissions, companyfacts and filing `index.json`.
- Agent tool interface: nine typed tools. `resolve_entity` is implemented; the rest are stubs.
- CLI: `edgar resolve`, `edgar record-fixture`, `edgar ledger init`, plus stub commands.
- DuckDB ledger schema, with a sandboxed read-only connection for agent SQL.
- Recorded EDGAR fixtures, live smoke tests (opt-in) and a golden-values template.
- CI: lint, format, strict type checking, tests, pip-audit, action-pin verification; CodeQL,
  OpenSSF Scorecard and a release workflow with SBOM and build provenance.
- Documentation: SECURITY.md, threat model, ADRs, architecture, development and data-integrity
  guides.
- Apache License 2.0.

### Security
- Dependencies pinned exactly, locked with hashes, wheels only, with a 7-day cooldown before
  adopting new versions; Dependabot for uv and GitHub Actions.
- `main` protected by a ruleset (pull requests, required checks, signed commits, linear
  history); release tags immutable; secret scanning with push protection.

[Unreleased]: https://github.com/cabbilger/financial-services-prototype/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/cabbilger/financial-services-prototype/releases/tag/v0.1.0
