# ADR-0010: First-party page counts

- Status: Accepted
- Date: 2026-11-28
- Deciders: maintainer
- Amended: 2026-11-30, the stress site moved from `https://stress.burkebilger.com` to `https://liquidity.burkebilger.com`; the old host
  301s to the new one and is no longer an allowed origin.
- Amended: 2026-11-30, the landing page `https://burkebilger.com` joins as site `home`, with the same
  tagged and untagged streams and its own privacy note.

## Context
Release spec Workstream 0.2 asks for first-party page counts on this site
(`https://evals.burkebilger.com`) and on `https://liquidity.burkebilger.com`, without cookies,
third-party scripts or stored IP addresses. This supersedes ADR-0007 for that purpose only.
Threat model row: T10.

## Decision
A Cloudflare Worker at `metrics.burkebilger.com` (free plan) exposes one endpoint, `POST /v`,
and writes to D1. There are two streams:
- **Tagged views** (`?r=<tag>` on links the maintainer shares) store only the allowlisted tag,
  the allowlisted page and the hour. There's no country, no organization and no suppression.
- **Untagged views** store hour, site, allowlisted page, referrer domain, Cloudflare country
  and network organization, and device class (mobile/desktop). Owner reports fold country and
  organization groups of fewer than five visits into Other.

No IP address, full user agent, full referrer URL, cookie, browser storage or identifier that
links visits is stored. Origins, pages and tags come from allowlists in `wrangler.toml`:
unknown paths are dropped, and unknown tags are stored as untagged views. Production allows
only the two `https://` site origins; localhost origins exist only in `wrangler.dev.toml`.
The browser does not send when Do Not Track or Global Privacy Control is set.

Rate limiting uses a keyed digest of the IP that changes daily, held only in Cloudflare's
short-lived rate-limit counters. An hourly Cron Trigger deletes rows older than 90 days.

**Bot filtering is best-effort.** Keep Bot Fight Mode off for the `burkebilger.com` zone.
It can challenge legitimate beacons, and the free plan cannot exempt the collector endpoint.
The client skips the beacon when `navigator.webdriver` is true. The Worker uses origin, page
and tag allowlists, applies the rate limit, and discards requests whose user agent matches
`bot|crawler|spider` (case-insensitive). The user agent is checked only in memory.

Use the reserved `zz-test` tag for tagged production smoke tests. The owner report excludes
that tag from daily totals, page totals and the tag breakdown.

Headless browsers that hide `webdriver` and use a normal user agent will still be counted.

## Consequences
- The counts aren't authoritative. CORS doesn't authenticate senders, and Origin, referrer,
  screen size and user agent can all be forged. Rate limits are approximate.
- The data isn't guaranteed to be non-personal. Rare metadata combinations, or a tag sent to one
  person, can identify who opened a link.
- Deletion at 90 days depends on the hourly job; a failing job delays it. D1 Time Travel
  backups on the free plan can keep deleted rows for up to 7 more days.
- Cloudflare processes IP addresses at the edge, even though this application never writes them.
- CSP keeps `script-src 'self'` and adds only `connect-src https://metrics.burkebilger.com`.

## Verification
- `metrics/tests/worker.test.mjs`: schema rejection, path and tag allowlists, CORS, bot
  user-agent drop, retention cutoff, no IP or user agent in any write.
- `metrics/tests/client.test.mjs`: DNT, GPC and `navigator.webdriver` respected; only allowed
  fields sent.
- `metrics/tests/test_config.py`: production origins are exactly the three sites; no localhost.
- `metrics/tests/test_report.py`: small-group suppression in the owner report.
- CI job `page-counts`.
