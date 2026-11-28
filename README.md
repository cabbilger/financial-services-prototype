# Finance Eval Workbench (`edgar_core`)

A library and CLI for retrieving SEC EDGAR data in which every returned value carries a link to its source.

[![CI](https://github.com/cabbilger/financial-services-prototype/actions/workflows/ci.yml/badge.svg)](https://github.com/cabbilger/financial-services-prototype/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/cabbilger/financial-services-prototype/badge)](https://scorecard.dev/viewer/?uri=github.com/cabbilger/financial-services-prototype)
[![CodeQL](https://github.com/cabbilger/financial-services-prototype/actions/workflows/codeql.yml/badge.svg)](https://github.com/cabbilger/financial-services-prototype/actions/workflows/codeql.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

## Status
Early development: Phase 1A (scaffolding) of [SPEC.md](SPEC.md). `edgar resolve` works end to
end; the other tools and commands are typed stubs that report "not implemented yet". The first
release is [v0.1.0](https://github.com/cabbilger/financial-services-prototype/releases/tag/v0.1.0).
Interfaces may change before 1.0.

## What it does
`edgar_core` fetches public data from SEC EDGAR: the ticker maps, submissions, XBRL company
facts, and filing archives. Every request goes through one HTTP client that declares a contact
User-Agent, rate-limits itself, caches responses on disk, and can run fully offline from that
cache. Tools return either a value with provenance records (source URL, retrieval time, CIK and,
where relevant, accession and XBRL tag, unit and period) or an explicit "not found" with a
reason. It is the data layer for a planned evaluation workbench for finance questions.

## Quickstart
```sh
uv sync --locked
export SEC_USER_AGENT="YourAppName you@example.com"   # use your own contact address
uv run edgar resolve AAPL
```
```text
0000320193  Apple Inc.  [AAPL (Nasdaq)]  match=ticker
  source: https://www.sec.gov/files/company_tickers_exchange.json
  retrieved_at: 2026-11-28T17:13:32.346265+00:00
```
Run it again with `EDGAR_OFFLINE=1` to get the same answer from the cache, with no network
access.

## Usage
- `edgar resolve <ticker | CIK | name> [--json]`: candidates ranked best first, with
  provenance. Ambiguous names are flagged rather than guessed.
- `edgar ledger init`: creates the local DuckDB ledger schema.
- `edgar record-fixture <url> <name>`: saves an SEC response as a test fixture (maintainers).

Settings, offline mode, fixtures and tests are covered in
[docs/development.md](docs/development.md); the design is in
[docs/architecture.md](docs/architecture.md).

## Data sources and SEC fair access
All data comes from public SEC endpoints on `www.sec.gov`, `data.sec.gov` and `efts.sec.gov`,
and the client refuses any other host. Following the SEC's
[guidance for accessing EDGAR data](https://www.sec.gov/os/accessing-edgar-data), it:
- requires a declared User-Agent with a contact address (`SEC_USER_AGENT`);
- limits itself to 8 requests per second per process;
- backs off on 429 and 5xx responses and honors `Retry-After`;
- caches responses with conditional revalidation, so repeated runs don't re-download.

Tests and CI make no SEC requests.

## Data integrity
- **Provenance:** every tool result carries at least one source record; absence is an explicit
  `NotFound`, never a default value.
- **Golden values:** a template for figures hand-verified against filing documents by the
  maintainer. It is currently empty, so its test is skipped.
- **Property tests:** CIK and accession normalization are tested with Hypothesis, and the models
  are tested against recorded EDGAR responses.
- **Known data limitations** (for example: `fy`/`fp` describe the filing, not the period;
  comparatives repeat across filings; segment facts aren't in company facts; non-GAAP figures
  aren't in XBRL) are listed in [docs/data-integrity.md](docs/data-integrity.md).

## Security
Outbound requests are limited to SEC hosts, agent SQL runs in a sandboxed read-only DuckDB
connection, and dependencies and CI actions are pinned and checked in CI. The rules, and the
test that enforces each one, are in [SECURITY.md](SECURITY.md), with the reasoning in the
[threat model](docs/threat-model.md) and [ADRs](docs/adr/).

The [OpenSSF Scorecard](https://scorecard.dev/viewer/?uri=github.com/cabbilger/financial-services-prototype)
should be read in context: this is a new, single-maintainer repository, so checks such as
Code-Review, Contributors and Maintained score low for structural reasons.

## Verifying a release
Each `v*` release is built in CI and publishes the package, a CycloneDX SBOM
(`edgar-core.cdx.json`), `SHA256SUMS` and a build-provenance attestation. To verify a
downloaded file:
```sh
gh attestation verify <file> --repo cabbilger/financial-services-prototype
sha256sum -c SHA256SUMS
```

## Limitations and roadmap
- Only entity resolution is implemented. Filings, documents, full-text search, fact series,
  frames and Form D/C offerings are typed stubs, planned for Phase 1B.
- `resolve_entity` covers only companies in the SEC ticker map, which means those with a listed
  ticker.
- Later phases (not started): evaluation cases and graders, an agent with replayable traces, a
  workflow UI and a public replay site. See [SPEC.md](SPEC.md) and
  [docs/foundation-plan.md](docs/foundation-plan.md).

## Reporting vulnerabilities
Please use GitHub's
[private vulnerability reporting](https://github.com/cabbilger/financial-services-prototype/security/advisories/new)
rather than a public issue. See [SECURITY.md](SECURITY.md).

## License and disclaimer
Licensed under the [Apache License 2.0](LICENSE). Changes are recorded in
[CHANGELOG.md](CHANGELOG.md).

For research and demonstration. Not investment, legal, tax or accounting advice. Data is retrieved from SEC EDGAR as-is; accuracy is not guaranteed. Not affiliated with or endorsed by the U.S. Securities and Exchange Commission.
