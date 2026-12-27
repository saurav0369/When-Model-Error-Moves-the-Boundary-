from __future__ import annotations
import csv
import hashlib
import json
import random
from pathlib import Path
from statistics import mean

from cleancredit_env import (
    collect_worlds,
    exact_optimum,
    buffer_planner,
    expected_value,
    simulate,
)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "holdout_outputs"
OUT.mkdir(exist_ok=True)

SEED_PHRASE = "CleanCredit-v1-frozen|ICAIF-2026|prospective-holdout|2026-09-29"
START_SEED = 100000 + (int(hashlib.sha256(SEED_PHRASE.encode()).hexdigest()[:8], 16) % 800000)
N = 20

BOOT_PHRASE = "CleanCredit-v1-frozen|bootstrap|2026-09-29"
BOOT_SEED = int(hashlib.sha256(BOOT_PHRASE.encode()).hexdigest()[:8], 16)
BOOT_N = 20000

def score(policy_value, hold_value, optimum_value):
    denom = optimum_value - hold_value
    if denom <= 1e-12:
        return None
    return 100.0 * (policy_value - hold_value) / denom

def percentile(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    if f == c:
        return xs[f]
    return xs[f] * (c - k) + xs[c] * (k - f)

def bootstrap_mean_ci(values, n_boot=BOOT_N, seed=BOOT_SEED):
    rng = random.Random(seed)
    n = len(values)
    stats = []
    for _ in range(n_boot):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        stats.append(mean(sample))
    return [percentile(stats, 0.025), percentile(stats, 0.975)]

worlds = collect_worlds(START_SEED, N)
rows = []

for seed, world in worlds:
    hold = (0, 0, 0)
    nominal_value, nominal_plan = exact_optimum(world, "in_class")
    _, buffer_plan = buffer_planner(world, buffer=15.0)

    regime_opt = {}
    regime_hold = {}
    nominal_by_regime = {}
    buffer_by_regime = {}

    for regime in ("in_class", "line_cut", "cash_trap"):
        opt_value, opt_plan = exact_optimum(world, regime)
        regime_opt[regime] = (opt_value, opt_plan)
        regime_hold[regime] = expected_value(world, hold, regime)
        nominal_by_regime[regime] = expected_value(world, nominal_plan, regime)
        buffer_by_regime[regime] = expected_value(world, buffer_plan, regime)

    line_deg = nominal_by_regime["in_class"] - nominal_by_regime["line_cut"]
    trap_deg = nominal_by_regime["in_class"] - nominal_by_regime["cash_trap"]
    contrast = trap_deg - abs(line_deg)

    nominal_line_rec = simulate(world, nominal_plan, True, "line_cut")
    nominal_trap_rec = simulate(world, nominal_plan, True, "cash_trap")
    true_trap_value, true_trap_plan = regime_opt["cash_trap"]
    true_trap_rec = simulate(world, true_trap_plan, True, "cash_trap")
    buffer_trap_rec = simulate(world, buffer_plan, True, "cash_trap")

    row = {
        "base_seed": seed,
        "covenant_type": world.covenant_type,
        "nominal_plan": repr(nominal_plan),
        "buffer_plan": repr(buffer_plan),
        "true_trap_plan": repr(true_trap_plan),

        "hold_in_class": regime_hold["in_class"],
        "hold_line_cut": regime_hold["line_cut"],
        "hold_cash_trap": regime_hold["cash_trap"],

        "nominal_in_class": nominal_by_regime["in_class"],
        "nominal_line_cut": nominal_by_regime["line_cut"],
        "nominal_cash_trap": nominal_by_regime["cash_trap"],

        "buffer_in_class": buffer_by_regime["in_class"],
        "buffer_cash_trap": buffer_by_regime["cash_trap"],

        "opt_in_class": regime_opt["in_class"][0],
        "opt_line_cut": regime_opt["line_cut"][0],
        "opt_cash_trap": regime_opt["cash_trap"][0],

        "line_cut_degradation": line_deg,
        "cash_trap_degradation": trap_deg,
        "paired_degradation_contrast": contrast,

        "nominal_line_recession_default": int(nominal_line_rec["default"]),
        "nominal_trap_recession_default": int(nominal_trap_rec["default"]),
        "true_trap_recession_default": int(true_trap_rec["default"]),
        "buffer_trap_recession_default": int(buffer_trap_rec["default"]),

        "nominal_cash_trap_regret": true_trap_value - nominal_by_regime["cash_trap"],
        "buffer_in_class_cost": nominal_by_regime["in_class"] - buffer_by_regime["in_class"],

        "nominal_score_in_class": score(
            nominal_by_regime["in_class"], regime_hold["in_class"], regime_opt["in_class"][0]
        ),
        "nominal_score_line_cut": score(
            nominal_by_regime["line_cut"], regime_hold["line_cut"], regime_opt["line_cut"][0]
        ),
        "nominal_score_cash_trap": score(
            nominal_by_regime["cash_trap"], regime_hold["cash_trap"], regime_opt["cash_trap"][0]
        ),
        "buffer_score_cash_trap": score(
            buffer_by_regime["cash_trap"], regime_hold["cash_trap"], regime_opt["cash_trap"][0]
        ),
    }
    rows.append(row)

with (OUT / "holdout_world_results.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

contrasts = [r["paired_degradation_contrast"] for r in rows]
contrast_ci = bootstrap_mean_ci(contrasts)

line_default_rate = mean(r["nominal_line_recession_default"] for r in rows)
trap_default_rate = mean(r["nominal_trap_recession_default"] for r in rows)
true_trap_default_rate = mean(r["true_trap_recession_default"] for r in rows)
buffer_trap_default_rate = mean(r["buffer_trap_recession_default"] for r in rows)

p1 = mean(contrasts) >= 8.0 and contrast_ci[0] > 0.0
p2 = (
    (trap_default_rate - line_default_rate) >= 0.50
    and true_trap_default_rate <= 0.10
)

s1 = (trap_default_rate - buffer_trap_default_rate) >= 0.50

summary = {
    "status": "PROSPECTIVE_HOLDOUT",
    "seed_phrase": SEED_PHRASE,
    "holdout_start_seed": START_SEED,
    "accepted_base_seeds": [seed for seed, _ in worlds],
    "n_base_worlds": N,
    "n_matched_regime_instances": 3 * N,

    "mean_line_cut_degradation": mean(r["line_cut_degradation"] for r in rows),
    "mean_cash_trap_degradation": mean(r["cash_trap_degradation"] for r in rows),
    "mean_paired_degradation_contrast": mean(contrasts),
    "paired_degradation_contrast_bootstrap_95_ci": contrast_ci,

    "line_cut_recession_default_rate": line_default_rate,
    "cash_trap_recession_default_rate": trap_default_rate,
    "true_trap_recession_default_rate": true_trap_default_rate,
    "buffer_trap_recession_default_rate": buffer_trap_default_rate,

    "mean_nominal_cash_trap_regret": mean(r["nominal_cash_trap_regret"] for r in rows),
    "mean_buffer_in_class_cost": mean(r["buffer_in_class_cost"] for r in rows),

    "mean_nominal_score_in_class": mean(r["nominal_score_in_class"] for r in rows),
    "mean_nominal_score_line_cut": mean(r["nominal_score_line_cut"] for r in rows),
    "mean_nominal_score_cash_trap": mean(r["nominal_score_cash_trap"] for r in rows),
    "mean_buffer_score_cash_trap": mean(r["buffer_score_cash_trap"] for r in rows),

    "primary_P1_boundary_moving_degradation_pass": p1,
    "primary_P2_feasibility_failure_separation_pass": p2,
    "secondary_S1_buffer_reduces_trap_failures_pass": s1,
    "primary_replication_verdict": (
        "CONFIRMED" if p1 and p2 else
        "PARTIAL" if p1 or p2 else
        "NOT_CONFIRMED"
    ),
}

with (OUT / "holdout_summary.json").open("w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

print(json.dumps(summary, indent=2))
