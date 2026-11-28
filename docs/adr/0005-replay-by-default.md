# ADR-0005: Public site replays recorded runs by default

- Status: Proposed
- Date: 2026-11-28
- Deciders: maintainer

## Context
Live model calls cost money and can be abused (threat model T5). Live SEC traffic from many
visitors risks breaking fair access (T7).

## Decision
The public site serves recorded runs and precomputed SEC snapshots. Live mode is off by
default, sits behind an owner-controlled switch and a daily budget kill switch, and requires
authentication.

## Consequences
The demo costs nothing in model calls regardless of traffic. Live results need an explicit
opt-in.

## Verification
To be defined in foundation step 3: edge service tests and k6 load test.
