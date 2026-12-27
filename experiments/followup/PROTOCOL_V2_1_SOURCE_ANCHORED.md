# CleanCredit v2.1 — Source-Anchored Balanced Follow-up

Status: FROZEN SPECIFICATION BEFORE NEW INTERVENTION OUTCOMES  
Freeze date: 2026-09-30

## 1. Purpose

Test whether the CleanCredit feasibility-boundary mechanism persists in a fresh balanced sample of the two synthetic constraint families, and characterize sensitivity to pre-specified working-capital shock magnitude and nominal boundary distance.

This is a new, separately frozen replication/robustness study. It does not modify the original 20-world holdout.

## 2. Source lineage and limitation

The exact `CleanCredit-v1-frozen` pre-run archive and its holdout seed manifest are not currently available. Therefore this study is **not** described as a hash-continuous extension of the original v1 holdout.

Execution is anchored instead to the recovered original development source package `CleanCredit_v0_dev.zip`, whose archive SHA-256 is:

`e9477aaa687a9d9b7ef3838d0f92c315a3b77aab4d5f17d1f8a83557e2af5ba1`

The anchored `cleancredit_env.py` SHA-256 is:

`dad462fa21d10091a1f394f1206084600ec95b09146ef352fba7eb27ddeff7d8`

The source package reproduces its archived 40-world development outputs exactly. This establishes integrity of the recovered development implementation, but does **not** prove byte identity with the unavailable v1 frozen environment.

Any paper using this follow-up must disclose this lineage distinction.

## 3. Population

Target exactly:
- 20 accepted `min_cash` worlds;
- 20 accepted `leverage` worlds;
- total N = 40.

Candidate generation, parameter ranges, exact optimization, and nominal admission logic are taken unchanged from the anchored `cleancredit_env.py`.

A candidate is accepted only if:
1. its generated `covenant_type` matches the requested family; and
2. `in_target_population(world)` returns true using nominal/in-class information only.

No intervention outcome, true stressed optimum, shock result, or failure label may affect acceptance.

## 4. Fresh deterministic candidate seeds

For family `F` in `{min_cash, leverage}` and integer candidate index `k >= 0`:

`digest = SHA256("CleanCredit-v2.1-source-anchored|F|k")`

`seed = 1_000_000_000 + (int(first_8_bytes(digest), big_endian) mod 1_000_000_000)`

Thus all candidate seeds lie in `[1_000_000_000, 1_999_999_999]`.

The entire development scan range `4000..4291` is excluded by construction. The unavailable original v1 holdout seed list cannot be audited for exact disjointness; use of a cryptographically namespaced billion-scale seed domain makes accidental overlap unlikely but not impossible. This limitation must be reported.

Scan at most 1,000,000 candidate indices per family. If 20 accepted worlds cannot be obtained, stop without changing the generator or admission criteria.

## 5. Two-stage execution discipline

Stage A (nominal-only selection):
- verify source hash;
- generate candidates;
- evaluate only nominal acceptance information;
- write the full candidate audit and accepted seed/world manifest;
- hash these files.

Then create a pre-outcome freeze manifest binding:
- this protocol hash;
- source hash;
- preparation-script hash;
- execution-script hash;
- accepted-seed-manifest hash.

Only after that manifest exists may Stage B evaluate intervention outcomes.

## 6. Frozen interventions

For each accepted world, compute the nominal plan once under `in_class`.

Evaluate that same plan under:
- `in_class`;
- `line_cut` sanity check;
- working-capital drain sizes `{5, 10, 15, 20}`.

For every shock size, compute the exact true-regime optimum over the same discrete plan class.

Shock magnitude is implemented only via `dataclasses.replace(world, trap_size=shock)`; the anchored source file is never modified.

## 7. Terminology

The source variable `default` is reported as **benchmark constraint failure**, defined exactly as in the source:
- post-draw cash below zero, or
- active benchmark headroom below zero.

It is not a legal, technical, or payment default.

## 8. Primary follow-up estimands at the historical 15-unit anchor

Report separately for `min_cash` and `leverage`:
1. nominal-plan recession-conditional benchmark constraint-failure rate;
2. true-regime-optimum recession-conditional failure rate;
3. mean normalized achievable value of the nominal plan;
4. mean raw objective degradation relative to the line-cut sanity check;
5. paired-bootstrap 95% CI for mean degradation and normalized value.

No pooled headline may replace family-specific reporting.

This follow-up is estimation-first; no post-hoc pass/fail threshold will be introduced.

## 9. Shock-sensitivity analysis

For each family and shock in `{5,10,15,20}`, report:
- nominal-plan failure rate + exact 95% Clopper-Pearson CI;
- true-optimum failure rate + exact 95% Clopper-Pearson CI;
- mean normalized achievable value + paired-bootstrap 95% CI;
- mean raw degradation + paired-bootstrap 95% CI;
- mean minimum realized headroom.

The shock grid is robustness evidence. No familywise significance claim is made across shock levels.

## 10. Boundary-distance analysis

Define nominal boundary distance from the recession branch before any intervention:
- `min_cash`: nominal recession `min_headroom`;
- `leverage`: `min(nominal recession min_cash, nominal recession min_headroom)`.

Pre-specified equal-width bins over the nominal target interval:
- Near: `[2.0, 4.6666666667)`;
- Middle: `[4.6666666667, 7.3333333333)`;
- Far: `[7.3333333333, 10.0]`.

For every shock and family, report bin counts and failure rates. Also report Spearman correlation between nominal boundary distance and raw degradation as descriptive evidence.

No bin may be redefined after outcome inspection.

## 11. Statistical procedures

Binary proportion interval: exact two-sided 95% Clopper-Pearson.  
Continuous paired bootstrap: 20,000 percentile replicates, resampling base world within family.  
Bootstrap RNG seed: `20260930`.  
Spearman correlations are descriptive; no multiplicity-adjusted significance claim is made.

Normalized achievable value in regime `r`:

`100 * (J_r(nominal_plan) - J_r(hold)) / (J_r(true_optimum_r) - J_r(hold))`

when the denominator is positive.

Raw degradation for a shock:

`J_line_cut(nominal_plan) - J_shock(nominal_plan)`.

## 12. Reporting rules

All accepted worlds and all pre-specified shock outcomes must be retained, including null, mixed, or adverse results.

The final artifact must include:
- source hashes;
- protocol + hash;
- candidate audit;
- accepted seed/world manifest;
- pre-outcome freeze manifest;
- full world-level outcomes;
- summary JSON/CSV;
- analysis script;
- figures;
- final result hash manifest.

No AEI files or unrelated research artifacts may enter this package.

## 13. Interpretation boundary

Even a clean result supports only robustness within this recovered synthetic development-source implementation. It does not establish real-world prevalence, real default probabilities, production performance, superiority to learned/robust controllers, or AEI validation.
