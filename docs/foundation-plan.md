# Security and Scalability Foundation Plan

Applies to both repositories (Liquidity Stress Test and Finance Eval Workbench) unless marked.
Principle: controls proportionate to the real threats, every decision written down, and every claim verifiable by an outside tool. No claim of compliance with any organization's internal standard.

## 0. Threat model first (`docs/threat-model.md`)
Assets: the SEC contact identity, model-provider API keys, the owner's spend budget, visitor-entered data, site integrity, the owner's GitHub/Google/Cloudflare accounts.
Adversaries and vectors:
| Threat | Vector | Primary controls |
| --- | --- | --- |
| Supply-chain compromise | Malicious package or GitHub Action version | Locked + hashed deps, SHA-pinned actions, 7-day cooldown, no install scripts, Scorecard, CodeQL |
| Account takeover | Stolen credentials or tokens | Phishing-resistant 2FA, no long-lived deploy keys (OIDC), branch protection, signed commits |
| Prompt injection | Instructions hidden in filing text | Read-only tools, egress allowlist, untrusted-content labelling, step/token caps, injection eval cases |
| Data exfiltration via tools | Agent sends data to an attacker URL or reads local files | HTTP host allowlist with redirect checks; DuckDB external access disabled and configuration locked |
| Cost abuse | Bots hammering live mode | Replay by default, auth for live mode, Turnstile, per-IP rate limits, daily budget kill switch |
| Client-side injection (XSS) | Malicious content rendered in the page | Strict CSP with hashes/nonces, Trusted Types, no `innerHTML` with untrusted data, no third-party scripts |
| Violating SEC fair access at scale | Many visitors trigger many SEC requests | Central edge cache + one global rate limiter for all SEC traffic |
Each row names the test or check that proves the control works.

## 1. Source and supply chain
- Lockfiles with hashes; locked installs in CI; direct dependencies pinned exactly. (Done or in progress.)
- All GitHub Actions pinned to full commit SHAs; `permissions: contents: read` by default; `persist-credentials: false`; no `pull_request_target`. (In progress.)
- Dependabot for packages and actions, 7-day cooldown, no auto-merge; security alerts on.
- CodeQL code scanning.
- OpenSSF Scorecard Action, results published to the Security tab and a badge in the README.
- Branch protection on `main`: pull requests required, required status checks, no force pushes, linear history.
- Signed commits (SSH signing key), required on `main`.
- Secret scanning with push protection.
- SBOM generated in CI for each release (CycloneDX).
- Build provenance attestations for the deployed site bundle (GitHub artifact attestations), so a reviewer can verify the live bundle came from a specific commit.
- Policy tests in CI that fail if any of the above regresses (unpinned action, missing permissions block, unpinned dependency).

## 2. Build and deploy pipeline
- Deploys run only from CI, not from a laptop.
- Keyless authentication: GitHub OIDC to Google Cloud via Workload Identity Federation for Firebase; Cloudflare API token scoped to one Worker and stored as an environment secret.
- GitHub Environments: `preview` (automatic, per pull request, Firebase preview channels) and `production` (manual approval by the owner).
- Reproducible builds: pinned toolchain versions (Node, uv, Python); the build is deterministic from the lockfile.
- Post-deploy smoke test: checks headers, CSP, and that the served bundle hash matches the attested build.

## 3. Static site runtime hardening
- Strict CSP using hashes or nonces; `script-src` with no `unsafe-inline`; `wasm-unsafe-eval` only where WebAssembly requires it (workbench), documented.
- Trusted Types enforced.
- Subresource Integrity for any non-inline asset not served from the same origin (target: none).
- `Strict-Transport-Security` with a long max-age. Do not submit to the HSTS preload list without a deliberate decision: preload applies to every subdomain of burkebilger.com and is slow to undo.
- `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp` (cross-origin isolation, which also enables multithreaded DuckDB-WASM in the workbench).
- `Permissions-Policy` denying unused features; `Referrer-Policy: strict-origin-when-cross-origin` or stricter; `X-Content-Type-Options: nosniff`; `frame-ancestors 'none'`.
- No cookies, no analytics, no third-party scripts, self-hosted fonts.
- Verifiable target: Mozilla HTTP Observatory grade A+ for both sites, recorded in the README with the scan date.

## 4. Live-mode edge service (workbench; Cloudflare Worker)
- Off by default; a `LIVE_MODE` switch and a daily budget counter that disables live calls when reached.
- Authentication: owner passcode exchanged for a short-lived signed token; or visitor-supplied model key held in browser memory only and never logged.
- Bot protection: Cloudflare Turnstile on live-mode requests.
- Per-IP and global rate limits.
- Strict request validation against schemas; size limits on inputs.
- Egress allowlist: sec.gov hosts and the configured model provider only; checked on every redirect.
- CORS restricted to the site's own origin.
- Secrets only in Worker secrets; never in the client bundle or the repo.
- Logs: structured, no secrets, no visitor-entered content, short retention.

## 5. AI-specific controls (workbench)
- Every agent tool is read-only; no tool can choose a destination outside the egress allowlist.
- Filing text and tool outputs are wrapped and labelled as untrusted data in prompts.
- Model outputs are validated against schemas before use; numbers come from deterministic code, not the model.
- Caps per run: maximum steps, tokens and wall-clock time.
- Prompt-injection cases included in the eval pack, so the defenses are tested, not asserted.
- Data policy documented: only public filings and synthetic data are ever sent to free-tier models.

## 6. Scalability
- Static assets on a CDN; heavy computation (stress-test engine, SQL, Python) runs in the browser, so capacity grows with visitors at no server cost.
- Replay mode makes the public demo's model cost zero regardless of traffic.
- SEC traffic: precomputed snapshots for the public demo; for live mode, an edge cache plus a single global rate limiter, so total SEC traffic stays within fair-access limits however many visitors arrive.
- Performance budgets enforced in CI: bundle size limits and Lighthouse CI thresholds.
- Load test the Worker with k6 at a stated target (e.g., 50 requests per second for 5 minutes) and record the results, including the rate limiter and kill switch behaving under load.

## 7. Operations
- Uptime check on both sites (free tier monitor).
- Billing and usage alerts on Google Cloud and Cloudflare.
- Runbook (`docs/runbook.md`): rotating keys, disabling live mode, rolling back a deploy, responding to a compromised dependency.
- Architecture Decision Records (`docs/adr/`) for the main choices: in-browser computation, replay-by-default, egress allowlist, keyless deploys, no analytics.

## 8. Public evidence
A short "Security and architecture" page on each site linking: the threat model, the Scorecard result, the Observatory grade, the attested build for the live bundle, and the ADRs.

## Sequence (time-boxed)
1. **Repository and supply chain** (section 1, threat model, ADR skeleton). One session.
2. **Pipeline and headers** (sections 2, 3), applied to the stress test first, then the workbench. One session. Then the public evidence page.
3. **Edge service skeleton** (sections 4, 5 controls, 6 load test), built before the agent so live mode inherits it. One session.
Then return to product work. Operations items (section 7) are added as each piece goes live.
