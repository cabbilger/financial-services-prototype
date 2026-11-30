# Page-count collector (Workstream 0.2)

Cloudflare Worker and D1 database on the free plan. Design and limits:
[ADR-0010](../docs/adr/0010-first-party-page-counts.md). One endpoint, `POST /v`; there is no
report endpoint.

## Files
- `worker.mjs`: validation, CORS, rate limiting, bot filter, writes, hourly 90-day purge.
- `wrangler.toml`: **production** config. Allowed origins are exactly
  `https://evals.burkebilger.com` and `https://liquidity.burkebilger.com`, plus
  `https://stress.burkebilger.com` until its redirect to the new host is verified; page and tag
  allowlists live here, not in the Worker source.
- `wrangler.dev.toml`: **dev only**, with localhost origins. Never deploy it.
- `migrations/`: D1 schema, applied with `wrangler d1 migrations apply`.
- `report.sql`: the private owner report.

## Local checks
```powershell
npm.cmd ci --ignore-scripts
npm.cmd test                      # unit tests (mocked bindings)
npm.cmd run test:local            # integration tests against a real local D1 binding
```
**Windows on ARM:** Cloudflare ships no arm64 Windows build of `workerd`, so `npm ci` skips
the locked `@cloudflare/workerd-windows-64` package. Download that exact locked version with
`npm pack`, check its sha512 against `package-lock.json`, and extract it into
`node_modules/@cloudflare/workerd-windows-64`; it runs under x64 emulation. Don't use
`npm ci --cpu=x64`, which swaps esbuild to x64 and breaks bundling under arm64 Node.

## Secrets
`RATE_SECRET` (32+ characters) is set with `npx.cmd wrangler secret put RATE_SECRET`. Never
store it in the repo, in `[vars]` or in `.dev.vars` that's committed.

## Owner report
```powershell
npx.cmd wrangler d1 execute finance-workbench-metrics --remote --file report.sql
```
Use `zz-test` for tagged production smoke tests. The report excludes it from all totals and
tag breakdowns. For checks that deliberately produce untagged rows, identify and remove only
the test rows after verification. Untagged country and organization groups under 5 fold into Other.

## Retention
The hourly Cron Trigger deletes rows older than 90 days. A failing job delays deletion; check
the Worker's Cron events in the dashboard. D1 Time Travel may keep deleted rows for up to 7 more
days. Worker logs and Wrangler telemetry are off in this config.

## Custom domain (maintainer step)
Add `metrics.burkebilger.com` as the Worker's **Custom Domain** in the Cloudflare dashboard.
Cloudflare creates the DNS record and certificate; don't add a CNAME yourself.
