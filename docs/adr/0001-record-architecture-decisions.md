# ADR-0001: Record architecture decisions

- Status: Accepted
- Date: 2026-11-28
- Deciders: maintainer

## Context
The foundation plan requires every decision to be written down and every claim to be checkable
by an outside party. Decisions made in chat or in commit messages get lost.

## Decision
Record each significant architectural or security decision as an ADR in `docs/adr/`, using
`template.md`. Each ADR names how compliance is verified.

## Consequences
A small writing cost per decision. Reviewers can trace why each control exists.

## Verification
`docs/adr/README.md` index; reviewers check that PRs changing architecture add or update an ADR.
