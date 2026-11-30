# Security

Rules for this repository and how each is enforced. "Test" means a check in
`tests/unit/` that runs in CI on every push and pull request.

## Reporting
Report a suspected vulnerability privately via **Security → Report a vulnerability** (GitHub
private vulnerability reporting is enabled). Do not open a public issue.

## Repository settings (configured 2026-11-28; verify with `gh api`)
- **Visibility:** public. Public data only, and the full-history secret scan was clean before
  the switch.
- **Ruleset `main protection`** on the default branch, with no bypass actors:
  - pull request required, review threads resolved;
  - required checks `check` (CI), `analyze (python)` and `analyze (actions)` (CodeQL), and the
    branch must be up to date;
  - signed commits required, linear history, no force push, no deletion.
  
  Merge methods: squash or rebase. Merge commits are disabled and auto-merge is off. GitHub
  signs squash merges, so squash is the default.
- **Ruleset `release tags immutable`:** `v*` tags can't be moved or deleted.
- **Secret scanning and push protection:** on. Non-provider patterns and validity checks need
  paid GitHub Secret Protection and are off.
- **Dependabot alerts and security updates:** on.

## Code scanning, Scorecard, SBOM, provenance
| Control | Where | Verify |
|---|---|---|
| CodeQL (`python`, `actions`, `security-extended`) on push, PR and weekly | `.github/workflows/codeql.yml` | Security → Code scanning |
| OpenSSF Scorecard, published, with SARIF uploaded | `.github/workflows/scorecard.yml` | README badge; `https://api.scorecard.dev/projects/github.com/cabbilger/financial-services-prototype` |
| CycloneDX 1.5 SBOM, checksums and build-provenance attestation for each `v*` release; Sigstore bundle attached as `.intoto.jsonl` | `.github/workflows/release.yml` | `gh attestation verify <file> --repo cabbilger/financial-services-prototype` |
| Action pins match their release tags | `scripts/verify_action_pins.py` (CI) | CI step log |
| Per-job permissions limited to an allowlist | `test_job_permissions_allowlisted` | CI |

## Dependencies
| Rule | Enforced by |
|---|---|
| `uv.lock` is committed, all packages come from `https://pypi.org/simple`, with sha256 hashes | `test_lockfile_committed_and_only_pypi`; CI `uv lock --check` |
| CI installs only from the lockfile | CI `uv sync --locked`, `UV_LOCKED=1` |
| Direct dependencies and the build backend are pinned with `==` | `test_direct_dependencies_pinned_exactly` |
| 7-day cooldown: uv never resolves a distribution uploaded in the last 7 days | `[tool.uv] exclude-newer = "7 days"`; `test_uv_cooldown_and_no_build` |
| Ask the maintainer before adding any dependency not already approved; record each approval | review; CLAUDE.md rule 9; `docs/dependencies.md` |
| Known vulnerabilities are checked on every CI run | CI step `pip-audit==2.10.1` against the exported, hashed lockfile |

**Direct dependencies, each checked against its official project (typosquat check, 2026-11-28):**

| Package | Official source |
|---|---|
| httpx | encode/httpx |
| pydantic | pydantic/pydantic |
| duckdb | duckdb/duckdb-python |
| typer | fastapi/typer |
| lxml | lxml.de |
| selectolax | rushter/selectolax |
| pytest | pytest-dev |
| hypothesis | HypothesisWorks |
| ruff | astral-sh |
| pyright | RobertCraigie/pyright-python (the standard PyPI wrapper for Microsoft's pyright) |
| PyYAML | yaml/pyyaml |
| types-PyYAML | python/typeshed |
| uv_build | astral-sh |

Repeat the check for any new dependency.

### Install scripts
No dependency runs code at install time:
- Every locked package installs from a prebuilt wheel (`test_lockfile_committed_and_only_pypi`).
- `[tool.uv] no-build = true` makes uv refuse to build any third-party source distribution.
- The only build that runs is this project's own code, built by `uv_build` (Astral, pinned).
- `pyright` needs Node.js. `pyright[nodejs]` supplies it from `nodejs-wheel-binaries`, which is
  locked and hashed. CI sets `PYRIGHT_PYTHON_GLOBAL_NODE=0` so pyright cannot fall back to its
  `nodeenv` path, which would download Node.js from nodejs.org at run time without a hash check.

## Update policy
- **Repository settings:** Dependabot alerts and Dependabot security updates are enabled
  (2026-11-28).
- **`.github/dependabot.yml`:** weekly version updates for `uv` and `github-actions`, with
  `cooldown: default-days: 7` (`test_dependabot_cooldown_and_ecosystems`). GitHub does not apply
  the cooldown to security updates; those arrive promptly by design.
- **No auto-merge:** the repository's `allow_auto_merge` setting is off. Every dependency PR is
  reviewed and merged by a person after CI passes.

## GitHub Actions
- Every `uses:` is pinned to a full 40-character commit SHA, with the version in a comment
  (`test_actions_pinned_to_full_sha`).
- Top-level `permissions: contents: read`. The repository default is also `read`
  (`test_least_privilege_and_safe_triggers`).
- Triggers are limited to `push`, `pull_request`, `workflow_dispatch` and `schedule`. Never
  `pull_request_target` or `workflow_run`, which run untrusted PR code with a privileged token.
- No secrets are used in CI (the same test). CI never calls the SEC (`EDGAR_OFFLINE=1`,
  `EDGAR_LIVE_TESTS=0`, plus the unit-test network guard).
- `actions/checkout` runs with `persist-credentials: false`
  (`test_checkout_does_not_persist_credentials`).
- `setup-uv` pins the uv version and disables caching, to avoid cache poisoning.

## Secrets
- A full-history scan on 2026-11-28 found no secrets and no personal email addresses. Commits
  use a GitHub noreply address.
- Secrets live only in environment variables. Later, for the public site, they go in
  Cloudflare Worker secrets (`wrangler secret put`). They are never placed in source code,
  never in `wrangler.toml` `[vars]`, and never in a browser bundle.
- `.env*` (except `.env.example`), `.dev.vars*`, `.wrangler/`, key files and credential files
  are gitignored (`test_secret_files_are_gitignored`, `test_no_secret_like_files_tracked`).
- `SEC_USER_AGENT` contains a contact email. It is read from the environment, never written to
  files or logs, and is sent only to SEC hosts (see Network egress).

## Workbench: agent tools and untrusted data
### Network egress
- `EdgarClient` contacts only `www.sec.gov`, `data.sec.gov` and `efts.sec.gov`. URLs must be
  https on the default port, with no credentials in them. It issues GET requests only.
- The host check runs before the cache lookup and again on every redirect hop, so no tool can
  send data, or the User-Agent, to an arbitrary URL. This includes tools that take a
  model-supplied URL, such as `get_document_text`. Tests: `tests/unit/test_http_allowlist.py`.
- Adding a host to `ALLOWED_HOSTS` is a security decision and requires review.

### Read-only tools
Every agent tool only reads: HTTP GET through `EdgarClient`, or the sandboxed ledger
connection. Commands that write (`record-fixture`, `ledger init`, the future `load`) are
CLI-only, run by the operator, and are never exposed as agent tools.

### Ledger SQL (`query_ledger`)
`connect_read_only()` opens DuckDB with:
- `read_only=True`
- `enable_external_access=false`
- extension autoload, autoinstall and community extensions off
- `lock_configuration=true`

`read_only` alone is not enough: without the other settings, SQL can read host files, write
files with `COPY … TO`, install extensions and make HTTP requests. Tests in
`tests/unit/test_ledger_sandbox.py` prove that `read_csv('/etc/passwd')`, reads of an existing
host file, HTTP/S3 reads, `COPY TO`, `ATTACH`, `INSTALL`/`LOAD`, `SET`/`RESET` of these options,
and database writes are all refused. `query_ledger` (Phase 1B) must use only this connection.

### Filing text is untrusted input
EDGAR documents are written by third parties and may contain text aimed at the agent
(prompt injection), malformed markup or hostile XML.
- Treat document text as data, never as instructions. When `get_document_text` and
  `search_full_text` are implemented (Phase 1B), their outputs must label the text as untrusted.
  No tool output can choose a URL outside the allowlist or trigger a write.
- Parse XML (Form D / Form C) with
  `lxml.etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)` and parse
  HTML with selectolax. Never evaluate content from a filing.
- Fixture names, CIKs, accession numbers and URL path parts are validated before use
  (`urls.py`, `fixtures.py`).

## Public replay site (later phase; requirements)
The site serves only recorded runs. When it exists, a stress test must confirm these headers on
every response, and CI or a post-deploy check must assert them:
- `Content-Security-Policy: default-src 'self'; script-src 'self'; object-src 'none';
  base-uri 'none'; frame-ancestors 'none'` (no `unsafe-inline` or `unsafe-eval`)
- `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy: no-referrer` (or `strict-origin-when-cross-origin`)
- No third-party scripts, fonts or CDNs: scripts are self-hosted. The approved first-party page-count collector is described in ADR-0010. Live model calls
  stay behind the owner-controlled switch, with keys held only in Worker secrets.

There is no web surface yet, so these checks are recorded here but not yet run.


## First-party page counts
Design: `docs/adr/0010-first-party-page-counts.md`. Collector: `metrics/` (Cloudflare Worker
and D1, free plan).

- **Stored:** tagged rows hold only a configured tag, configured page and hour. Untagged rows
  hold site, hour, configured page, referrer domain, country, network organization and device
  class. No IP address, full user agent, full referrer URL or visitor identifier is written to
  D1 (`worker.test.mjs`, `test_config.py`).
- **Opt-out:** the browser sends nothing under Do Not Track or Global Privacy Control.
- **Origins:** production `wrangler.toml` allows exactly `https://evals.burkebilger.com`,
  `https://liquidity.burkebilger.com` and `https://burkebilger.com`
  (`https://stress.burkebilger.com` now 301s to liquidity and is not allowed). Localhost
  origins exist only in `wrangler.dev.toml`, which is never deployed (`test_production_origins_are_exactly_the_three_sites`).
- **Rate limiting:** a keyed digest of the IP that changes daily, held only in Cloudflare's
  short-lived rate-limit state. Approximate, and CORS isn't authentication, so forged or
  inflated counts remain possible.
- **Bots (best-effort):** Bot Fight Mode stays off because it can challenge legitimate
  beacons and the free plan cannot exempt the collector endpoint. The client skips the beacon
  when `navigator.webdriver` is true. The Worker uses origin, page and tag allowlists and a
  rate limit, and discards requests with user agents matching `bot|crawler|spider`. The user
  agent is checked only in memory.
- **Retention:** an hourly job deletes rows after 90 days. Failed jobs can delay deletion, and
  D1 backups (Time Travel) may keep deleted rows for up to 7 more days.
- **Reports:** owner-only (`metrics/report.sql`, run with Wrangler); untagged country and
  organization groups under 5 fold into Other. Tagged results aren't suppressed, so a tag can
  identify which shared link was opened; rare metadata combinations may also identify a visitor.

## Workstream 0.4: Workbench npm audit (2026-11-29)

`npm audit` reported 14 moderate package findings in the locked `recruiter-demo` tree.
Every path starts at the direct dev dependency `firebase-tools@15.37.0`; it runs
the local Hosting emulator. `npm audit --omit=dev` reported zero findings.
The site ships the static `public/` directory. The asset builder bundles local
site scripts with esbuild and does not include Firebase CLI code.

| Package | Path under `recruiter-demo` (deduplicated) | Browser exposure | Disposition |
|---|---|---|---|
| `firebase-tools` | `firebase-tools` | Dev-only | Parent of remaining emulator findings |
| `@google-cloud/pubsub` | `firebase-tools → @google-cloud/pubsub` | Dev-only | Inherits the OpenTelemetry finding |
| `@opentelemetry/core` | `firebase-tools → @google-cloud/pubsub → @opentelemetry/core` | Dev-only | Patched release needs a major update beyond Pub/Sub's range |
| `archiver` | `firebase-tools → archiver` | Dev-only | Inherits the glob finding |
| `archiver-utils` | `firebase-tools → archiver → archiver-utils`; also through `zip-stream` | Dev-only | Inherits the glob finding |
| `exegesis` | `firebase-tools → exegesis` | Dev-only | Inherits the glob finding |
| `gaxios` | `firebase-tools → gaxios` | Dev-only | Inherits findings through `uuid` and `rimraf` |
| `gcp-metadata` | `firebase-tools → @google-cloud/pubsub → google-gax → google-auth-library → gcp-metadata` | Dev-only | Cleared by compatible lockfile re-resolution |
| `glob` | `firebase-tools → glob`; also through `archiver-utils`, `exegesis`, and `rimraf` | Dev-only | Patched release exceeds the existing dependency ranges |
| `google-gax` | `firebase-tools → @google-cloud/pubsub → google-gax` | Dev-only | Inherits the rimraf finding |
| `minimatch` | `firebase-tools → glob → minimatch` | Dev-only | Patched release exceeds glob's dependency range |
| `rimraf` | `firebase-tools → gaxios → rimraf`; also through `@google-cloud/pubsub → google-gax` | Dev-only | Inherits the glob finding |
| `uuid` | `firebase-tools → gaxios → uuid` | Dev-only | Patched release exceeds gaxios's dependency range |
| `zip-stream` | `firebase-tools → archiver → zip-stream` | Dev-only | Inherits the archiver-utils finding |

A non-forced npm audit fix reduced the total from 14 to 13 by re-resolving
`gcp-metadata` within its existing range. For the remaining findings, npm's
top-level suggestion is Firebase CLI 13.11.2, a major downgrade from the
current 15.37.0. The latest Firebase CLI release is already pinned. The
emulator accepts only the demo project's local requests in CI. Keep the
residual findings documented and recheck the dependency paths when Dependabot
proposes the next Firebase CLI update.

### Metrics deployment credential

The Cloudflare token `github-deploy-metrics` has the **Individual Workers Editor**
role scoped to `finance-workbench-metrics` only. It expires on **2027-11-29**.
Rotate it before **2027-11-29** and run the manual deployment verification from
`main` after replacing it.

GitHub stores the credential as `CLOUDFLARE_API_TOKEN` in the `metrics-production`
environment, which accepts deployments from `main`. `CLOUDFLARE_ACCOUNT_ID` is an
environment variable.
