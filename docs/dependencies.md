# Approved dependencies

CLAUDE.md rule 9: dependencies named in `SPEC.md`, `docs/specs/release-ai-lab-ready.md` or this
file are pre-approved. Ask the maintainer before adding anything else, then add a row here in
the same PR.

Every new dependency also gets the typosquat check from `SECURITY.md` (confirm the official
project) and follows the pinning and cooldown rules there.

**Columns:**
- **Scope:** `runtime` is shipped or required at run time. `dev` is tests and tooling only.
  `build` is needed only to build a package or bundle. Neither `dev` nor `build` dependencies are
  shipped to a browser or installed as a runtime requirement.
- **Approved:** the date the maintainer approved it. For backfilled rows the original approval
  date wasn't recorded, so it says *unknown*.
- **First committed:** the date the dependency first appeared in the repo, from git history.

## Approvals

| Dependency | Repo / location | Scope | Approved | First committed | Purpose |
|---|---|---|---|---|---|
| `PyYAML` | this repo, `pyproject.toml` dev group | dev | unknown | 2026-11-28 | Reads `tests/golden/golden_values.yaml` (`tests/golden/loader.py`) and the workflow files checked by `tests/unit/test_repo_policy.py`. |
| `types-PyYAML` | this repo, `pyproject.toml` dev group | dev | unknown | 2026-11-28 | Type stubs so strict pyright can check the PyYAML calls. |
| `pyright[nodejs]` | this repo, `pyproject.toml` dev group | dev | unknown | 2026-11-28 | The `nodejs` extra supplies Node from the hashed `nodejs-wheel-binaries` wheel, so pyright never downloads Node at run time (CI sets `PYRIGHT_PYTHON_GLOBAL_NODE=0`). |
| `Hypothesis` | this repo, `pyproject.toml` dev group | dev | unknown | 2026-11-28 | Property-based tests (also named in SPEC.md). |
| Wrangler (`wrangler`) | this repo, `metrics/package.json` | dev | unknown | 2026-11-28 | Cloudflare's CLI: deploys the page-count Worker, manages D1 and migrations, runs the local integration tests. The deployed Worker has no npm dependencies. |
| Cloudflare local runtime, x64 build (`@cloudflare/workerd-windows-64`) | this repo, `metrics/` (already in Wrangler's lockfile) | dev | unknown | 2026-11-28 | Workaround for Windows on ARM, which has no arm64 build. The exact locked version is added by hand after checking its sha512 against `package-lock.json`, and runs under x64 emulation. Local machine only, never committed. See `metrics/README.md`. |
| Firebase emulator tooling (`firebase-tools`) | this repo, `recruiter-demo/package.json` | dev | unknown | 2026-11-28 | Runs the Hosting emulator to check security and cache headers (`npm run test:hosting`). `@grpc/grpc-js` is overridden to 1.14.7. |
| Playwright (`@playwright/test`) | `liquidity-stress-test`, `package.json` | dev | unknown | 2026-11-26 | End-to-end tests against the local production build. |
| `fast-check` | `liquidity-stress-test`, `package.json` | dev | unknown | 2026-11-25 | Property-based tests for the stress-test engine (invariants, reconciliation). |
| `esbuild` | this repo, `recruiter-demo/package.json` | build | 2026-11-29 | 2026-11-28 | Builds the workbench site's content-hashed, self-hosted script bundles (`build-assets.mjs`). |
| `uv_build` | this repo, `pyproject.toml` `[build-system]` | build | 2026-11-29 | 2026-11-28 | Python build backend for this package (Astral, pinned). |
| lucide-static | this repo, recruiter-demo/package.json | build | 2026-11-29 | 2026-11-29 | Official Lucide SVGs, ISC license. Selected icons inline at build time with no runtime fetches or third-party origin. |


## Named in a spec (pre-approved, listed here for completeness)

| Dependency | Source | Scope |
|---|---|---|
| `httpx`, `pydantic`, `duckdb`, `typer`, `lxml`, `selectolax` | `SPEC.md` | runtime |
| `pytest`, `ruff`, `pyright` | `SPEC.md` | dev |
