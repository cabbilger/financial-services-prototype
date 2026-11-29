# Workstream 0.2 page counts

This candidate does not deploy automatically. The Worker has one POST endpoint and no
report endpoint. `wrangler.toml` contains the page and campaign-tag allowlists, plus a
placeholder for the not-yet-created recruiter origin and D1 database ID. Do not deploy
until those are replaced and the two exact origins and Cloudflare free plan are verified.

Set the `RATE_SECRET` with the Cloudflare secret command; never store it in the repo.
Apply `schema.sql` to the target D1 database. Configure the hourly Cron Trigger. Review
and monitor cleanup: live rows are deleted after 90 days, while Cloudflare D1 Free
backups may retain a deleted row for up to seven extra days. If writes or cron fail,
cleanup can be delayed. Cloudflare may process IPs at the edge even though no IP is
written to the application tables. Worker logs and Wrangler telemetry are disabled in
this configuration; other Cloudflare account-level logging must be reviewed separately.

The private owner report is `report.sql`. Run it from a Cloudflare-authenticated CLI,
for example `npx wrangler d1 execute finance-workbench-metrics --remote --file report.sql`.
The report combines untagged country and organization groups smaller than five into
Other; it does not suppress tagged link results.

Use `npm ci --ignore-scripts`, `npm test`, and `npx wrangler d1 execute
finance-workbench-metrics --local --file schema.sql` for local checks. The approved tag
allowlist lives in `wrangler.toml`, not the Worker source.

DNS stop: in the Cloudflare dashboard add `metrics.burkebilger.com` as the Worker's
Custom Domain. Cloudflare creates the DNS record and certificate; do not create a
conflicting CNAME. The owner must connect Cloudflare and complete that step before
live verification. The Worker, D1 database and both sites remain unpublished here.
