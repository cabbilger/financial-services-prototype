# Recruiter demo baseline

The recruiter site is a guest-only, read-only replay of public SEC evidence. Its Axon
assets originated from saved Site source `3247baaee6cab8f82ced712432668d3c9bb2878f`
and engine `f53476de3cdc7d3817e3e972bba293951e87777c`. Amazon, Apple and the selected
benchmark source documents are pinned under `evidence/` with provenance sidecars.

Build with `npm ci --ignore-scripts && npm run build`. Run `npm run test:assets` and
`node --test tests/guest-only.test.mjs`. The three Python build scripts validate the
pinned documents and generate the corresponding public JSON. This baseline makes no
live model calls and does not collect visitor data.

The maintainer-directed Firestore record deletion and deny-all rules were performed in
an earlier session, before this specification existed. As of the latest read-only
check, the retired collection contains zero documents and its deployed rules deny all
browser access. No additional data deletion is part of this PR.

The shared page-count disclosure uses the approved stress-site privacy page as its canonical
source. The workbench build renders the checked-in UTF-8 snapshot, so local builds need no
network. CI compares the snapshot with the canonical page and fails if the shared copy changes.
After an approved change to the stress notice is live, run
`node privacy-disclosure.mjs --sync` from this directory and review the snapshot diff.
The calculator-specific sentence stays on the stress site.
