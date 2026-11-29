# Stress-site integration

`page-counts.patch` is against `cabbilger/liquidity-stress-test` main at
`ab51aca7333a35e777863f2e0aa8cd58fe5e7ba8`. That repository is separate from this
PR; the patch is included here so the full Workstream 0.2 change can be reviewed in
one PR. It is not applied to the remote stress repository and is not deployed.

After approval, check the stress repository is still at that revision, apply the patch,
run its `npm test` and `npm run build`, and follow that repository's review and release
process. In the isolated local checkout, the patch passed 283 tests and its build.
It adds only page metadata to the beacon; financial inputs remain in the browser.
