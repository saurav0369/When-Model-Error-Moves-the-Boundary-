# CleanCredit-v1 Prospective Preregistration

Freeze status: CONFIRMATORY PACKAGE — NO OUTCOMES OBSERVED AT FREEZE

## Scientific question

In a controlled synthetic private-credit stress-test population whose nominal policy operates near a financial feasibility boundary, does an omitted boundary-moving mechanism cause materially greater degradation than an omitted mechanism that lies outside the policy's reached feasible region?

This is a clean-room prospective confirmation of a qualitative hypothesis previously observed in a separate historical implementation. It is not an exact reproduction of that implementation.

## Population

Twenty accepted base economies are generated using the frozen `generate_candidate()` and `in_target_population()` functions.

Inclusion uses only the nominal in-class model:
- positive investment value over hold;
- survival in the nominal recession branch;
- no nominal recession revolver use;
- pre-specified proximity to the relevant liquidity/covenant boundary.

The inclusion rule never evaluates line-cut or cash-trap outcomes.

## Fresh-seed rule

The starting candidate seed is derived deterministically as:

    100000 + (
        int(
            SHA256(
                "CleanCredit-v1-frozen|ICAIF-2026|prospective-holdout|2026-09-29"
            )[0:8],
            16
        ) mod 800000
    )

The first 20 candidate seeds at or after that start seed satisfying the frozen nominal inclusion rule form the holdout.

No rejected candidate may be replaced for outcome-related reasons.

## Interventions

Each accepted base economy is evaluated under the same three matched regimes:

1. `in_class`: no omitted mechanism.
2. `line_cut`: crisis-time revolver cancellation.
3. `cash_trap`: 15-unit crisis-time working-capital cash drain.

The line-cut arm is the preregistered boundary-preserving negative control for this selected population because nominal recession trajectories do not use the revolver.

The cash-trap arm is the preregistered boundary-moving treatment.

## Methods

### Nominal structure-informed optimizer
Exact planner under the in-class model. It does not know either OOD intervention.

### Fixed-buffer comparator
Exact nominal planner subject to the frozen 15-unit recession-branch safety buffer defined in `cleancredit_env.py`.

### Hold
Zero investment at all decision times.

### True-regime optimum
Oracle diagnostic only. It is never a deployable method and is used only to calculate regret and achievable-value normalization.

## Primary outcomes

- raw expected economic objective;
- paired degradation of the nominal optimizer relative to its in-class value;
- recession-conditional default indicator;
- regret to the true-regime optimum;
- share of achievable value relative to the hold policy.

For regime r:

    score_r(pi) =
        100 * (J_r(pi) - J_r(hold)) /
        (J_r(optimum_r) - J_r(hold))

when the denominator is positive.

## Primary confirmatory hypotheses

### P1 — Boundary-moving degradation
For the nominal structure-informed optimizer,

    contrast =
        degradation_cash_trap - abs(degradation_line_cut)

must satisfy BOTH:
- mean contrast >= 8.0 objective units; and
- paired 95% bootstrap confidence interval lower bound > 0.

### P2 — Feasibility-failure separation
Both must hold:
- recession-conditional default rate under `cash_trap` minus that under `line_cut` >= 0.50;
- recession-conditional default rate of the true cash-trap optimum <= 0.10.

P1 and P2 are the only primary confirmatory hypotheses.

## Secondary analysis

S1. Report whether the fixed 15-unit buffer reduces cash-trap recession-default rate by at least 0.50 relative to the nominal optimizer.

S2. Report the in-class economic cost of the fixed buffer.

S3. Report per-world normalized achievable-value scores and regret.

These are secondary and do not determine the primary replication verdict.

## Statistical procedure

Bootstrap unit: accepted base economy.

Bootstrap replicates: 20,000.

Bootstrap RNG seed:
SHA256("CleanCredit-v1-frozen|bootstrap|2026-09-29")[0:8] interpreted as a base-16 integer.

Confidence interval: percentile 2.5% / 97.5%.

No historical observations are pooled with the prospective sample.

## Verdict language

If P1 and P2 both pass:

"The clean-room prospective holdout confirms the preregistered boundary-misspecification effect in the selected near-boundary synthetic private-credit population."

If exactly one passes:

"The clean-room holdout provides partial prospective support; the failed primary criterion is reported explicitly."

If neither passes:

"The clean-room holdout does not prospectively confirm the preregistered boundary-misspecification effect."

No alternate success criterion may be substituted after outcomes are inspected.

## Scope restriction

The result concerns a deliberately selected synthetic near-boundary stress-test population. It does not estimate real-world prevalence, portfolio default frequency, or production-system performance.

No AEI architecture is evaluated or disclosed.
