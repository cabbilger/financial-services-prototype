# Threat model — Finance Eval Workbench

Scope: this repository (the `edgar_core` library, its CLI, CI and GitHub settings) and the parts
of the planned public site and live-mode edge service that depend on it. The Liquidity Stress Test
has its own copy of this document.

Status values:
- **In place:** implemented and proven by the named test or check.
- **Configured:** a GitHub or account setting; verify it with the named check.
- **Planned:** not built yet; its phase is named.

Every "In place" claim must be checkable by running the listed test or tool. A claim that can't
be checked is not counted.

## Assets
| Asset | Why it matters |
|---|---|
| SEC contact identity (`SEC_USER_AGENT`) | Personal email. Misuse could get the contact blocked by the SEC or expose it. |
| Model-provider API keys (later) | Direct spend, and abuse attributed to the owner. |
| Owner's spend budget | Free tiers are the cost target; overruns are real money. |
| Visitor-entered data (later) | Queries and keys typed into the site. |
| Site and release integrity | Visitors and reviewers must be able to trust that what's served matches a reviewed commit. |
| Owner accounts: GitHub, Google, Cloudflare | Taking over any one compromises everything above. |
| Golden values | Hand-verified ground truth. Tampering silently corrupts evaluations. |

## Trust boundaries
1. **SEC EDGAR → library.** Responses and filing text are untrusted, third-party content.
2. **Model → tools.** Tool arguments come from a model that may have read injected text, so they're untrusted.
3. **PyPI / GitHub Actions → build.** Third-party code runs in CI and on the developer's machine.
4. **Contributor → `main`.** Code reaches `main` only through review and CI.
5. **Visitor → site / edge service (later).** Unauthenticated and possibly hostile.

## Threats and controls

### T1. Supply-chain compromise
Vector: a malicious package version or GitHub Action.

| Control | Proof | Status |
|---|---|---|
| Lockfile with sha256 hashes, all from pypi.org; locked installs | `test_lockfile_committed_and_only_pypi`; CI `uv lock --check`, `uv sync --locked` | In place |
| Direct dependencies pinned with `==` | `test_direct_dependencies_pinned_exactly` | In place |
| 7-day cooldown (uv `exclude-newer`, Dependabot `cooldown`) | `test_uv_cooldown_and_no_build`, `test_dependabot_cooldown_and_ecosystems` | In place |
| No install scripts: wheels only, `no-build = true`, Node from a hashed wheel | `test_lockfile_committed_and_only_pypi`; CI env `PYRIGHT_PYTHON_GLOBAL_NODE=0` | In place |
| Actions pinned to full SHAs; `contents: read`; `persist-credentials: false`; no `pull_request_target` | `test_actions_pinned_to_full_sha`, `test_least_privilege_and_safe_triggers`, `test_checkout_does_not_persist_credentials`, `test_job_permissions_allowlisted` | In place |
| Known-vulnerability audit | CI step `pip-audit`; Dependabot alerts | In place / Configured |
| Static analysis | CodeQL workflow (`python`, `actions`); required check on `main` | In place |
| Independent posture score | OpenSSF Scorecard workflow; badge in README | In place |
| SBOM and provenance for releases | Release workflow: CycloneDX SBOM + build-provenance attestation, verify with `gh attestation verify` | In place (first exercised at the first `v*` release) |

### T2. Account takeover
Vector: stolen credentials, a session token or a leaked PAT.

| Control | Proof | Status |
|---|---|---|
| Phishing-resistant 2FA (passkey or security key) on GitHub, Google, Cloudflare | Account settings; GitHub org/user security log | Configured by owner |
| `main` protected: PRs required, required checks, no force push, linear history | Ruleset `main protection`; `gh api repos/cabbilger/financial-services-prototype/rulesets` | Configured |
| Signed commits required on `main` | Ruleset rule `required_signatures`; GitHub "Verified" badge | Configured (squash merges are GitHub-signed; local signing needs the owner's SSH key) |
| No long-lived deploy keys: GitHub OIDC to Google / Cloudflare-scoped token in an Environment | Deploy workflow review | Planned (foundation step 2) |
| Secret scanning with push protection | Repository security settings | Configured |

### T3. Prompt injection
Vector: instructions hidden in filing text, search results or tool output.

| Control | Proof | Status |
|---|---|---|
| Every agent tool is read-only | Tool registry review; write paths are CLI-only (`SECURITY.md`) | In place (by construction) |
| No tool can choose a destination outside the allowlist | `tests/unit/test_http_allowlist.py` | In place |
| Filing text labelled as untrusted data in prompts | Agent prompt tests | Planned (Phase 1B / agent loop) |
| Model outputs schema-validated; numbers computed by deterministic code | Output schema tests | Planned (agent loop) |
| Step, token and wall-clock caps per run | Agent loop tests | Planned (agent loop) |
| Injection cases in the eval pack | Eval pack | Planned (eval pack) |

### T4. Data exfiltration through tools
Vector: the agent sends data to an attacker URL, or reads or writes local files.

| Control | Proof | Status |
|---|---|---|
| HTTP host allowlist (3 SEC hosts), https only, default port, no userinfo, GET only, re-checked on every redirect | `tests/unit/test_http_allowlist.py` | In place |
| User-Agent (contact email) sent only to SEC hosts | Same allowlist tests | In place |
| DuckDB: read-only, external access off, extensions off, configuration locked | `tests/unit/test_ledger_sandbox.py` (local and system files, HTTP/S3, `COPY`, `ATTACH`, `INSTALL`, `SET`, writes) | In place |
| Hostile XML handled safely (no entities, no network) | Parser tests | Planned (Phase 1B, `get_offering`) |

### T5. Cost abuse (live mode)
Vector: bots or scripts hammering live mode.

| Control | Proof | Status |
|---|---|---|
| Replay by default; live mode off unless switched on by the owner | Edge service tests | Planned (foundation step 3) |
| Auth for live mode, Turnstile, per-IP and global rate limits, daily budget kill switch | k6 load test results, kill-switch test | Planned (foundation step 3) |

### T6. Client-side injection (XSS)
Vector: malicious content (for example filing text) rendered in the page.

| Control | Proof | Status |
|---|---|---|
| Strict CSP with hashes/nonces, Trusted Types, no `innerHTML` with untrusted data, no third-party scripts | Mozilla HTTP Observatory A+; post-deploy header check | Planned (foundation step 2) |

### T7. Violating SEC fair access
Vector: one client, or many visitors, sending too many requests.

| Control | Proof | Status |
|---|---|---|
| Declared User-Agent required; refuses to run without it | `tests/unit/test_config.py`, `test_user_agent_enforced_before_any_request` | In place |
| Process-wide limiter at 8 req/s (ceiling 10); backoff on 429/5xx; honors `Retry-After` | `tests/unit/test_ratelimit.py`, `tests/unit/test_http.py` | In place |
| CI never calls the SEC | CI env `EDGAR_OFFLINE=1`; unit-test network guard | In place |
| Public site serves precomputed snapshots; live mode uses one edge cache and one global limiter | Edge service load test | Planned (foundation step 3) |

### T8. Tampering with ground truth
Vector: golden values edited by an agent or an unreviewed change.

| Control | Proof | Status |
|---|---|---|
| Golden values entered only by the maintainer; schema-validated | CLAUDE.md rule 6; `tests/unit/test_golden.py` | In place |
| Changes to `tests/golden/` reach `main` only via a PR with passing checks | Ruleset `main protection` | Configured |

## Residual risks and assumptions
- A compromised maintainer machine defeats most repo controls. Mitigations are 2FA, the
  passphrase on the signing key, and review on GitHub.
- `uvx pip-audit` in CI resolves pip-audit's own dependencies outside the lockfile, under the
  same 7-day cooldown. It runs without secrets and with a read-only token.
- Dependabot's cooldown does not apply to security updates; those PRs need extra review.
- Solo maintainer: PRs are required but need 0 approvals, because GitHub doesn't let authors
  approve their own PRs. The review control is the required checks plus the owner reading each
  PR. Scorecard's Code-Review check will score low for this reason.
- Scorecard's Branch-Protection check can read only part of the settings without an admin
  token. The workflow deliberately uses no extra token, so that check may score lower than the
  real configuration.

## Review
Revisit this document whenever a new trust boundary is added (site, edge service, agent loop)
and before each deployment phase.


### T10. Page-count privacy and manipulation

Tagged counts retain only tag, page and hour. Untagged counts retain limited network
metadata and device class; rare combinations can still identify a visitor. Unknown
paths are dropped and unknown tags are treated as untagged. Browser opt-out signals
prevent sending. Bot filtering is best-effort (Bot Fight Mode, `navigator.webdriver`,
a user-agent keyword drop with nothing stored). CORS is not authentication; forged requests remain possible despite
approximate rate limiting. Only the owner can query D1, and small untagged country
and organization groups are combined in reports. The hourly deletion job and D1
backup window must be monitored; see ADR-0010. Cloudflare may process IP addresses
at the edge even though the application does not write them to D1.
