# Development

## Setup
Requirements: [uv](https://docs.astral.sh/uv/). uv installs Python 3.12 and every locked
dependency.

```sh
uv sync --locked
export SEC_USER_AGENT="YourAppName you@example.com"   # PowerShell: $env:SEC_USER_AGENT = "..."
```

`SEC_USER_AGENT` must be "AppName contact@email", which is the SEC's declared-User-Agent rule.
Without it, or if it's malformed, every network call fails before anything is sent. Use your
own contact address, and never commit it.

## Settings (environment variables)
| Variable | Default | Meaning |
|---|---|---|
| `SEC_USER_AGENT` | (required for network) | declared User-Agent |
| `EDGAR_CACHE_DIR` | `.edgar_cache` | on-disk HTTP cache |
| `EDGAR_CACHE_FRESHNESS_SECONDS` | `86400` | age before conditional revalidation |
| `EDGAR_RATE_LIMIT_RPS` | `8` | requests per second, at most 10 |
| `EDGAR_OFFLINE` | `0` | `1`: serve only from cache; a miss is an error |
| `EDGAR_LOG_FILE` | `.edgar_cache/requests.jsonl` | one JSON line per request |
| `EDGAR_MAX_RETRIES` | `5` | retries on 429 / 5xx / transport errors |
| `EDGAR_TIMEOUT_SECONDS` | `30` | per-request timeout |
| `EDGAR_LEDGER_PATH` | `data/ledger.duckdb` | DuckDB ledger file |

## Commands
| Command | Status |
|---|---|
| `edgar resolve <query> [--json]` | ticker, CIK or name → CIK with provenance |
| `edgar record-fixture <url> <name> [--force]` | fetch an SEC URL live into `tests/fixtures/` |
| `edgar ledger init [--path P]` | create the DuckDB schema |
| `edgar filings / facts / frame / doc / search / offering / load / sql` | stubs: print "not implemented yet" (Phase 1B) |

## Offline mode
`EDGAR_OFFLINE=1` serves responses only from the cache, at any age, and needs no
`SEC_USER_AGENT`. A request that isn't cached fails with `OfflineCacheMiss`. It never falls back
to the network or to a default value. Run a command once online to fill the cache.

## Checks
```sh
uv run ruff check && uv run ruff format --check && uv run pyright && uv run pytest
```
`uv run pytest` runs `tests/unit` only. Unit tests never touch the network, and a guard fails
any real transport use.

## Recording fixtures (manual)
```sh
uv run edgar record-fixture https://data.sec.gov/submissions/CIK0000320193.json submissions_CIK0000320193.json
```
- Only `https://www/data/efts.sec.gov` URLs are accepted.
- The body is saved byte-for-byte, next to a `<name>.meta.json` (URL, `retrieved_at`, status,
  sha256). `test_every_fixture_has_matching_provenance_sidecar` checks the hash.
- The unit-test helper `recorded_handler()` serves each fixture at the URL it came from.
- Every fixture, why it exists and the EDGAR behavior it pins are listed in
  [fixtures.md](fixtures.md).
- Keep fixtures small: prefer a small filer when a large one isn't needed (for example the
  companyfacts fixture uses CIK 2098707, at 44 KB, not Apple's 3.9 MB).

## Live smoke tests
```sh
EDGAR_LIVE_TESTS=1 uv run pytest tests/live
```
These make three or four real requests (ticker map, one submissions file, one companyfacts
file) through the rate-limited client, with a temporary cache. They are never run in CI.

## Workflow
`main` is protected: branch, commit (signed), open a PR, then squash-merge after the required
checks pass. See [CLAUDE.md](../CLAUDE.md) and [SECURITY.md](../SECURITY.md).
