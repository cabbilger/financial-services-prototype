# ADR-0006: Keyless deploys from CI only

- Status: Proposed
- Date: 2026-11-28
- Deciders: maintainer

## Context
Long-lived deploy keys on a laptop or in repo secrets are a takeover path (threat model T2).

## Decision
Deploys run only from CI:
- Google Cloud / Firebase via GitHub OIDC and Workload Identity Federation;
- Cloudflare via an API token scoped to one Worker, stored as a GitHub Environment secret.

`production` requires the owner's manual approval.

## Consequences
No deploy credentials on developer machines. Deploys depend on GitHub Actions being available.

## Verification
To be defined in foundation step 2: deploy workflow review; Environment protection rules.
