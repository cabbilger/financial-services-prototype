# Analytics design decision

We use two separate first-party measurement streams. Tagged views contain only an
allowlisted campaign tag, allowlisted page and hour. Untagged views contain site, page,
hour, referrer domain, Cloudflare country and network organization, and device class.
No user ID, raw IP, user-agent, full referrer, cookie or browser storage is recorded.
The browser honors Do Not Track and Global Privacy Control. The collector rate limiter
uses a keyed daily-changing digest; Cloudflare holds short-lived rate-limit counters.
For untagged country and organization reports, groups under five are merged into Other.
Tagged results are not suppressed. Origins, pages and tags are allowlisted; unknown paths are dropped and unknown tags become untagged views. The approved tag list is in Worker configuration.

The data is not guaranteed to be non-personal: unusual combinations and deliberately
chosen tags can identify a link recipient. CORS is not client authentication. An attacker
can spoof Origin, referrer and screen size; counts are therefore not authoritative.
The Worker ignores Cloudflare-verified bots when the signal exists, but cannot guarantee
all bots are identified. A scheduled job deletes rows after 90 days; failures can delay
removal and must be monitored. Cloudflare D1 Free time-travel backups may preserve deleted
rows for up to seven additional days. No paid service is enabled.
