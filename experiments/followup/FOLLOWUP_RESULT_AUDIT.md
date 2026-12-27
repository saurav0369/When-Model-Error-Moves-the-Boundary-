# CleanCredit v2.1 Follow-up Result Audit

## Integrity status

All frozen-hash and row-count checks pass.

- Recovered development ZIP SHA-256: `e9477aaa687a9d9b7ef3838d0f92c315a3b77aab4d5f17d1f8a83557e2af5ba1`
- Anchored `cleancredit_env.py`: `dad462fa21d10091a1f394f1206084600ec95b09146ef352fba7eb27ddeff7d8`
- Protocol: `3af4df1005b8a5a054537641d1d3c7593c4d2bd7442ad2f30e953ffa79bff5b7`
- Accepted-world manifest: `42571c199bb319074921d7416a37c81c8c65c3e3d57ce3b2ef1ff3eae54b00b8`
- Pre-outcome freeze manifest: `e487aea4835d2ac2833bc33933bbd37fc7e0b6b08597746b45ca39f3f72bd9a2`

The recovered source reproduces the archived development summary and CSV byte-for-byte. The new seed-selection stage accepted exactly 20 worlds per family before any follow-up intervention outcome was computed.

## Historical-anchor result (15-unit shock)

Minimum-cash (`n=20`):
- nominal-plan constraint failures: 14/20 (70%)
- exact 95% CI: 45.7-88.1%
- true-optimum failures: 0/20
- mean normalized achievable value: 47.1%
- mean degradation: 13.83
- degradation 95% bootstrap CI: [10.24, 17.40]

Leverage-style (`n=20`):
- nominal-plan constraint failures: 17/20 (85%)
- exact 95% CI: 62.1-96.8%
- true-optimum failures: 0/20
- mean normalized achievable value: 49.4%
- mean degradation: 16.42
- degradation 95% bootstrap CI: [13.70, 19.06]

## Pre-specified shock sweep

- Minimum-cash failure rates at 5/10/15/20: 0% / 10% / 70% / 100%.
- Leverage-style failure rates at 5/10/15/20: 0% / 40% / 85% / 100%.
- True stressed optimum: 0 failures in all 160 family-shock world evaluations.
- Line-cut sanity check: 0 failures in all 40 worlds.

## Boundary-distance diagnostic

At the 10-unit intermediate shock, using bins frozen before outcomes:
- minimum-cash: 2/3 failures in the near bin vs 0/17 in middle/far;
- leverage-style: 8/10 failures in the near bin vs 0/10 in middle/far.

This is descriptive mechanism evidence, not a new primary significance claim.

## Interpretation boundary

This is a separately frozen, source-anchored robustness study. The exact original v1 pre-run archive was unavailable for byte-for-byte comparison, so the new study is not described as a hash-continuous replication of v1. It strengthens within-generator cross-family and shock-sensitivity evidence but does not establish real-world prevalence or production-system performance.
