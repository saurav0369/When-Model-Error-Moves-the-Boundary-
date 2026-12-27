from __future__ import annotations
import csv, hashlib, json, math, random, sys
from dataclasses import replace
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "source_anchor"
sys.path.insert(0, str(SRC))
from cleancredit_env import World, exact_optimum, expected_value, simulate  # noqa

SOURCE_EXPECTED = "dad462fa21d10091a1f394f1206084600ec95b09146ef352fba7eb27ddeff7d8"
SHOCKS = (5.0, 10.0, 15.0, 20.0)
BOOT_N = 20_000
BOOT_SEED = 20260930


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_world(d):
    return World(**d)


def normalized_value(world, plan, regime):
    plan_v = expected_value(world, plan, regime)
    hold_v = expected_value(world, (0,0,0), regime)
    opt_v, opt_plan = exact_optimum(world, regime)
    denom = opt_v - hold_v
    score = float("nan") if denom <= 0 else 100.0 * (plan_v - hold_v) / denom
    return score, plan_v, hold_v, opt_v, opt_plan


def main():
    if sha256_file(SRC / "cleancredit_env.py") != SOURCE_EXPECTED:
        raise RuntimeError("Source hash mismatch")
    freeze_path = ROOT / "pre_outcome" / "PRE_OUTCOME_FREEZE_MANIFEST.json"
    if not freeze_path.exists():
        raise RuntimeError("PRE_OUTCOME_FREEZE_MANIFEST.json missing; refuse to execute")
    freeze = json.load(freeze_path.open())
    accepted_path = ROOT / "pre_outcome" / "accepted_worlds_nominal_only.json"
    if sha256_file(accepted_path) != freeze["accepted_worlds_sha256"]:
        raise RuntimeError("Accepted world manifest hash mismatch")

    accepted = json.load(accepted_path.open())["accepted"]
    rows = []
    for rec in accepted:
        family = rec["family"]
        seed = rec["seed"]
        world0 = load_world(rec["world"])
        nominal_value, nominal_plan = exact_optimum(world0, "in_class")
        in_rec = simulate(world0, nominal_plan, True, "in_class")
        line_value = expected_value(world0, nominal_plan, "line_cut")
        line_rec = simulate(world0, nominal_plan, True, "line_cut")
        boundary_distance = rec["nominal_boundary_distance"]

        # Baseline row for sanity transparency
        rows.append({
            "family": family, "seed": seed, "shock": 0.0, "regime": "line_cut",
            "nominal_plan": repr(nominal_plan), "boundary_distance": boundary_distance,
            "nominal_inclass_value": nominal_value, "line_cut_value": line_value,
            "nominal_plan_value": line_value, "raw_degradation_vs_line_cut": 0.0,
            "nominal_recession_failure": int(line_rec["default"]),
            "true_optimum_recession_failure": 0,
            "normalized_value": 100.0,
            "min_headroom": line_rec["min_headroom"], "min_cash": line_rec["min_cash"],
        })

        for shock in SHOCKS:
            world = replace(world0, trap_size=shock)
            score, plan_v, hold_v, opt_v, opt_plan = normalized_value(world, nominal_plan, "cash_trap")
            shock_rec = simulate(world, nominal_plan, True, "cash_trap")
            opt_rec = simulate(world, opt_plan, True, "cash_trap")
            rows.append({
                "family": family, "seed": seed, "shock": shock, "regime": "cash_trap",
                "nominal_plan": repr(nominal_plan), "boundary_distance": boundary_distance,
                "nominal_inclass_value": nominal_value, "line_cut_value": line_value,
                "nominal_plan_value": plan_v, "raw_degradation_vs_line_cut": line_value - plan_v,
                "nominal_recession_failure": int(shock_rec["default"]),
                "true_optimum_recession_failure": int(opt_rec["default"]),
                "normalized_value": score,
                "min_headroom": shock_rec["min_headroom"], "min_cash": shock_rec["min_cash"],
                "true_optimum_value": opt_v, "hold_value_regime": hold_v,
                "true_optimum_plan": repr(opt_plan),
            })

    outdir = ROOT / "results"; outdir.mkdir(exist_ok=True)
    fields = sorted({k for r in rows for k in r.keys()})
    with (outdir / "world_level_outcomes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    with (outdir / "world_level_outcomes.json").open("w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, sort_keys=True, allow_nan=True)
    print(f"Wrote {len(rows)} rows")

if __name__ == "__main__":
    main()
