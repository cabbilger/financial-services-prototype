# ADR-0007: No analytics, cookies or third-party scripts

- Status: Superseded by ADR-0009 for first-party page counts; no third-party scripts remain.
- Date: 2026-11-28
- Deciders: maintainer

## Context
Third-party scripts weaken CSP and add supply-chain and privacy risk (threat model T6).
Analytics are not needed to meet the project goals.

## Decision
No analytics, no cookies, no third-party scripts or fonts. Everything is self-hosted.

## Consequences
No traffic insights beyond CDN-level aggregate metrics. A strict CSP becomes achievable.

## Verification
To be defined in foundation step 2: CSP `script-src 'self'`; Mozilla HTTP Observatory; a
post-deploy check that no third-party origins load.
