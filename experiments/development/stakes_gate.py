from __future__ import annotations
import csv
import json
from pathlib import Path
from statistics import mean

from cleancredit_env import (
    collect_worlds, exact_optimum, buffer_planner, expected_value, simulate
)

DEV_START_SEED = 4000
DEV_N = 40
OUT = Path(__file__).resolve().parent / "dev_outputs"
OUT.mkdir(exist_ok=True)

worlds = collect_worlds(DEV_START_SEED, DEV_N)
rows = []

for seed, world in worlds:
    nominal_value, nominal_plan = exact_optimum(world, "in_class")
    hold_plan = (0, 0, 0)
    hold_value = expected_value(world, hold_plan, "in_class")

    line_value = expected_value(world, nominal_plan, "line_cut")
    trap_value = expected_value(world, nominal_plan, "cash_trap")

    true_trap_value, true_trap_plan = exact_optimum(world, "cash_trap")
    buffer_value, buffer_plan = buffer_planner(world, buffer=15.0)
    buffer_trap_value = expected_value(world, buffer_plan, "cash_trap")

    in_rec = simulate(world, nominal_plan, True, "in_class")
    line_rec = simulate(world, nominal_plan, True, "line_cut")
    trap_rec = simulate(world, nominal_plan, True, "cash_trap")
    true_trap_rec = simulate(world, true_trap_plan, True, "cash_trap")
    buffer_trap_rec = simulate(world, buffer_plan, True, "cash_trap")

    rows.append({
        "seed": seed,
        "covenant_type": world.covenant_type,
        "nominal_plan": repr(nominal_plan),
        "buffer_plan": repr(buffer_plan),
        "true_trap_plan": repr(true_trap_plan),
        "hold_value": hold_value,
        "nominal_value": nominal_value,
        "line_cut_value": line_value,
        "cash_trap_value": trap_value,
        "true_trap_optimum": true_trap_value,
        "buffer_nominal_value": buffer_value,
        "buffer_cash_trap_value": buffer_trap_value,
        "nominal_minus_hold": nominal_value - hold_value,
        "line_cut_degradation": nominal_value - line_value,
        "cash_trap_degradation": nominal_value - trap_value,
        "cash_trap_regret": true_trap_value - trap_value,
        "nominal_recession_default": int(in_rec["default"]),
        "line_cut_recession_default": int(line_rec["default"]),
        "cash_trap_recession_default": int(trap_rec["default"]),
        "true_trap_recession_default": int(true_trap_rec["default"]),
        "buffer_trap_recession_default": int(buffer_trap_rec["default"]),
        "nominal_recession_min_cash": in_rec["min_cash"],
        "nominal_recession_min_headroom": in_rec["min_headroom"],
        "nominal_recession_max_revolver": in_rec["max_revolver"],
    })

with (OUT / "dev_world_results.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

summary = {
    "status": "DEVELOPMENT_ONLY_NOT_CONFIRMATORY",
    "dev_start_seed": DEV_START_SEED,
    "n_worlds": DEV_N,
    "mean_nominal_minus_hold": mean(r["nominal_minus_hold"] for r in rows),
    "mean_abs_line_cut_degradation": mean(abs(r["line_cut_degradation"]) for r in rows),
    "mean_cash_trap_degradation": mean(r["cash_trap_degradation"] for r in rows),
    "cash_trap_recession_default_rate": mean(r["cash_trap_recession_default"] for r in rows),
    "line_cut_recession_default_rate": mean(r["line_cut_recession_default"] for r in rows),
    "true_trap_recession_default_rate": mean(r["true_trap_recession_default"] for r in rows),
    "buffer_trap_recession_default_rate": mean(r["buffer_trap_recession_default"] for r in rows),
    "mean_cash_trap_regret": mean(r["cash_trap_regret"] for r in rows),
}

gates = {
    "G1_investment_has_stakes": summary["mean_nominal_minus_hold"] >= 15.0,
    "G2_line_cut_is_boundary_preserving_control":
        summary["mean_abs_line_cut_degradation"] <= 0.5
        and summary["line_cut_recession_default_rate"] == 0.0,
    "G3_cash_trap_is_material_but_not_inevitable":
        0.50 <= summary["cash_trap_recession_default_rate"] <= 0.95,
    "G4_true_stressed_optimum_remains_feasible":
        summary["true_trap_recession_default_rate"] == 0.0,
    "G5_simple_buffer_is_safe_under_trap":
        summary["buffer_trap_recession_default_rate"] == 0.0,
}

summary["gates"] = gates
summary["all_gates_pass"] = all(gates.values())

with (OUT / "dev_summary.json").open("w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

print(json.dumps(summary, indent=2))
