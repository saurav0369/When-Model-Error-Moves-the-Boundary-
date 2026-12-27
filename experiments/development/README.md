# CleanCredit-v0-dev

Development-only clean-room synthetic private-credit benchmark.

## Scientific purpose

This package tests whether an omitted mechanism that moves a binding liquidity/covenant boundary is materially more damaging to a nominal structure-informed planner than an omitted mechanism that does not affect the policy's reached feasible region.

This package is **not** the historical September `family2_covenants` implementation and must never be described as an exact reproduction of it.

## Historical semantics intentionally retained

The clean-room environment retains only the documented qualitative semantics:

- operating cash flow;
- term debt and debt service;
- a revolving credit line;
- cross-default-style failure when liquidity/covenant feasibility is violated;
- minimum-cash or leverage-style covenant;
- investment opportunities;
- a disclosed recession beginning in period 6;
- recession halves operating cash flow;
- crisis-time revolver cancellation as the intended boundary-preserving OOD control;
- crisis-time working-capital drain as the boundary-moving OOD treatment.

All numerical parameter ranges in this package are new clean-room choices.

## Development population

`collect_worlds()` samples random candidate economies and applies a preregisterable geometry-only inclusion rule using **only the nominal in-class model**.

Accepted worlds must:

1. have an economically meaningful investment opportunity;
2. survive the nominal recession;
3. use no revolver in the nominal recession path;
4. lie 2-10 units from the relevant liquidity/covenant boundary.

The inclusion rule never inspects cash-trap or line-cut outcomes.

This makes the benchmark a controlled **near-boundary mechanism stress test**. It is not an estimate of how frequently such conditions occur in real private-credit portfolios.

## Development gates

Run:

```powershell
python .\stakes_gate.py
```

The package passes development only if:

- G1: nominal optimization beats holding by at least 15 objective units on average;
- G2: revolver cancellation is effectively neutral and causes no recession defaults;
- G3: the fixed 15-unit working-capital drain causes recession default in 50-95% of nominal policies;
- G4: the true stressed optimum survives every cash-trap world;
- G5: the simple 15-unit nominal buffer comparator survives every cash-trap world.

These are stakes/calibration gates, not confirmatory findings.

## What happens after this package passes

Do **not** run a holdout from this package.

After the development gate is independently reproduced, create a separate `CleanCredit-v1-frozen` package containing:

- frozen environment;
- frozen method definitions;
- frozen metrics;
- fresh holdout seed-generation rule;
- preregistered hypotheses;
- source hashes;
- immutable output schema.

Only then should fresh holdout results be generated.

## Dependencies

Python 3.10+ only. No external packages are required for the simulator or stakes gate.

No API or LLM calls are used.
