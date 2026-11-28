# ADR-0002: Egress allowlist for all outbound HTTP

- Status: Accepted
- Date: 2026-11-28
- Deciders: maintainer

## Context
Agent tools accept model-chosen arguments, including URLs (`get_document_text`). A model that
reads injected filing text could be steered to send data, or the User-Agent containing the
owner's contact email, to an attacker. Threat model T3 and T4.

## Decision
`EdgarClient` contacts only `www.sec.gov`, `data.sec.gov` and `efts.sec.gov`:
- https on the default port, with no credentials in the URL;
- GET only;
- checked before the cache lookup and again on every redirect hop.

Adding a host requires a new ADR. The later edge service applies the same rule, plus the
configured model provider.

## Consequences
New data sources need an explicit decision. Redirects off the SEC hosts fail loudly rather than
being followed.

## Verification
`tests/unit/test_http_allowlist.py`; `ALLOWED_HOSTS` in `src/edgar_core/http.py`.
