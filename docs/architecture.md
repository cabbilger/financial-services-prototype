# Architecture

`edgar_core` is a small library with layers: tools sit on models and identifiers, which sit on
one HTTP client. Every network request goes through that client, and every value a tool returns
carries its provenance.

```
cli.py (Typer)              edgar resolve | record-fixture | ledger init | stubs
  │
tools/                      agent-facing tools: typed input/output models + docstrings
  │                         resolve_entity (implemented), 8 stubs (Phase 1B)
  ├── provenance.py         Provenance, Result[T] (≥1 provenance), NotFound
  ├── models/               pydantic models of EDGAR responses (unknown fields kept)
  ├── urls.py               CIK / accession normalization, URL builders
  │
http.py  EdgarClient        the only path to the network
  ├── allowlist check       www/data/efts.sec.gov, https, GET, every redirect hop
  ├── cache.py              on-disk cache keyed by URL (body + ETag/Last-Modified)
  ├── ratelimit.py          one process-wide limiter, 8 req/s default (ceiling 10)
  └── config.py             settings from the environment; SEC_USER_AGENT validation

ledger/                     DuckDB schema; sandboxed read-only connection for agent SQL
```

## Request flow: `EdgarClient.get(url)`

```
get(url)
 │
 ├─ check_url(url) ───────────────── not an allowed SEC host? → DisallowedURLError
 │
 ├─ cache.get(url)
 │    ├─ offline mode ─── entry? → return it (cache="hit", attempts=0)
 │    │                   none?  → OfflineCacheMiss
 │    └─ fresh entry? ─────────── → return it (cache="hit"), no network
 │
 ├─ settings.require_user_agent() ── missing/malformed → UserAgentError (nothing sent)
 │
 ├─ headers: User-Agent, Accept-Encoding: gzip, deflate,
 │           If-None-Match / If-Modified-Since when a stale entry exists
 │
 ├─ loop (up to max_retries + 1 attempts)
 │    ├─ rate_limiter.acquire()      every attempt, including retries
 │    ├─ send GET                    request hook re-checks host and method on each redirect
 │    ├─ 429 / 5xx / transport error → sleep Retry-After if sent (fail if > 300 s),
 │    │                                otherwise exponential backoff with jitter; retry
 │    └─ anything else               → stop
 │
 ├─ 304 → mark entry revalidated (cache="revalidated"); body from cache
 ├─ 200 → store body + validators (cache="miss")
 ├─ 404 → store a negative entry, raise EdgarHTTPError(404); replayed the same way, also offline
 ├─ other → EdgarHTTPError (no retry on 4xx other than 429); never falls back to a stale entry
 │
 └─ finally: one JSON log line {ts, url, status, cache, attempts, duration_ms[, error]}
```

### Rate limiter
Requests are spaced at least `1/rate` seconds apart, so no one-second window holds more than
`rate` requests, and idle time doesn't build up a burst allowance. Threads reserve slots under a
lock and sleep outside it. There is one limiter per process (`global_rate_limiter`); if a
stricter rate is configured later, the stricter rate wins.

### Cache
Each entry is two files named by `sha256(url)`: `<key>.body` and `<key>.json`. The metadata
file is written last and atomically, so a half-written entry is never read. Only 200 responses
and 404s are cached. A 404 is kept as a negative entry so that "EDGAR has no such resource"
(for example a tag a company never used) replays offline too. `validated_at` (the last download or 304) drives freshness and becomes
`retrieved_at` in provenance, so offline answers report when the data was actually fetched.

## Results and provenance
Tools return `Result[T]`, which holds a value plus at least one `Provenance` (URL,
`retrieved_at`, CIK, and where relevant the accession, form, filing date and XBRL
taxonomy/tag/unit/period/frame). When there's no answer they return `NotFound` with a reason and
the URLs consulted. They never return a default value in place of an answer.

`resolve_entity` downloads the SEC ticker-exchange map once (cached), groups rows by CIK, and
ranks matches:
1. exact ticker or CIK;
2. exact name, ignoring case, punctuation and corporate suffixes;
3. name prefix;
4. all query words contained in the name.

`ambiguous` is true when more than one candidate shares the best rank.

## Ledger
`ledger/schema.py` holds migration-free DDL for `companies`, `filings`, `facts` (one row per
fact occurrence, with provenance columns) and `documents`, plus a placeholder `facts_dedup`
view that will be finalized in Phase 1B. `connect_read_only()` is the only connection agent
SQL may use. It is read-only, with external access and extensions disabled and configuration
locked (ADR-0003).

## Testing layers
| Layer | Network | How |
|---|---|---|
| `tests/unit` | never (a guard fails any real transport use) | `httpx.MockTransport`, fake clock, recorded fixtures served at their original URLs |
| `tests/live` | yes, only with `EDGAR_LIVE_TESTS=1` | the real client: ticker map, one submissions file, one companyfacts file |
| `tests/golden` | no | maintainer-entered values; the loader skips while empty |

See also: [development.md](development.md), [threat-model.md](threat-model.md),
[adr/](adr/).
