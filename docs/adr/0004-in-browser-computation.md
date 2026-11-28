# ADR-0004: Heavy computation runs in the browser

- Status: Proposed
- Date: 2026-11-28
- Deciders: maintainer

## Context
The cost target is near zero, and traffic is unpredictable. Server-side compute scales cost with
visitors.

## Decision
Serve static assets from a CDN. Run SQL (DuckDB-WASM) and Python computation in the browser.
Enable cross-origin isolation (COOP/COEP) for multithreaded DuckDB-WASM, and allow
`wasm-unsafe-eval` only where WebAssembly needs it.

## Consequences
Capacity grows with visitors at no server cost. Initial load is heavier, so CI must enforce
bundle-size and Lighthouse budgets. No server-side secrets are available to the computation.

## Verification
To be defined in foundation step 2: performance budgets in CI; CSP review.
