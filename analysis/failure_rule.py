"""When does an omitted cash drain break the nominal plan?

The planner's own recession path fixes the answer before any drain is applied.
Call the liquidity left on that path the plan's slack:

    minimum-cash worlds      slack = lowest headroom + unused credit line
    leverage-style worlds    slack = lowest cash + min(unused line, lowest headroom)

A drain breaks the plan exactly when it is larger than the slack. In a
leverage-style world, drawing the line uses up debt capacity one for one, so the
smaller of the two is what counts.

This script checks the rule against the simulator on the 20 holdout worlds, on
the 40 follow-up worlds at every drain size, and on 2,000 fresh worlds, then
writes the failure rate at each drain size. It was written after the paper was
accepted and is not part of the frozen study.

    python analysis/failure_rule.py
"""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
from dataclasses import replace
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / "experiments" / "holdout" / "cleancredit_env.py"
HOLDOUT = ROOT / "experiments" / "holdout" / "holdout_outputs" / "holdout_world_results.csv"
FOLLOWUP = ROOT / "experiments" / "followup" / "results" / "world_level_outcomes.csv"
OUT = ROOT / "analysis" / "results"

FAMILIES = ("min_cash", "leverage")
DRAINS = (2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 17.5, 20.0)
FRESH_START = 2_000_000_000   # clear of the development, holdout and follow-up seeds
FRESH_PER_FAMILY = 1_000


def load_env():
    spec = importlib.util.spec_from_file_location("cleancredit_env", ENV)
    module = importlib.util.module_from_spec(spec)
    sys.modules["cleancredit_env"] = module
    spec.loader.exec_module(module)
    return module


env = load_env()


def slack(world, plan):
    """Drain the plan can absorb, read off its nominal recession path."""
    path = env.simulate(world, plan, recession=True, regime="in_class")
    line = world.rev_limit - path["max_revolver"]
    if world.covenant_type == "min_cash":
        return path["min_headroom"] + line
    return path["min_cash"] + min(line, path["min_headroom"])


def fails(world, plan, drain):
    """What the simulator says, with no use of the rule."""
    return env.simulate(replace(world, trap_size=drain), plan, True, "cash_trap")["default"]


def study_worlds():
    """(set, family, seed, slack, {drain: failed}) for the 60 study worlds, from the saved results."""
    rows = []
    with HOLDOUT.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            world = env.generate_candidate(int(r["base_seed"]))
            _, plan = env.exact_optimum(world)
            rows.append(("holdout", world.covenant_type, int(r["base_seed"]), slack(world, plan),
                         {15.0: r["nominal_trap_recession_default"] == "1"}))
    by_seed = {}
    with FOLLOWUP.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["regime"] == "cash_trap":
                by_seed.setdefault((r["family"], int(r["seed"])), {})[float(r["shock"])] = \
                    r["nominal_recession_failure"] == "1"
    for (family, seed), outcome in by_seed.items():
        world = env.generate_candidate(seed)
        _, plan = env.exact_optimum(world)
        rows.append(("followup", family, seed, slack(world, plan), outcome))
    return rows


def fresh_worlds():
    kept = {f: [] for f in FAMILIES}
    seed = FRESH_START
    while min(len(v) for v in kept.values()) < FRESH_PER_FAMILY:
        world = env.generate_candidate(seed)
        if len(kept[world.covenant_type]) < FRESH_PER_FAMILY and env.in_target_population(world):
            kept[world.covenant_type].append(world)
        seed += 1
    return kept


def main():
    OUT.mkdir(exist_ok=True)
    study = study_worlds()
    checks = [(s > d) != failed for _, _, _, s, out in study for d, failed in out.items()]
    report = {
        "study_worlds": {"checked": len(checks), "rule_agrees": sum(checks)},
        "fresh_worlds": {},
    }

    sweep = []
    for family, worlds in fresh_worlds().items():
        agree = total = at_max = 0
        failed = {d: 0 for d in DRAINS}
        slacks = []
        for world in worlds:
            _, plan = env.exact_optimum(world)
            s = slack(world, plan)
            slacks.append(s)
            at_max += sum(plan) == 3 * world.max_inv
            for d in DRAINS:
                outcome = fails(world, plan, d)
                failed[d] += outcome
                agree += outcome == (d > s)
                total += 1
        report["fresh_worlds"][family] = {
            "worlds": len(worlds),
            "checked": total,
            "rule_agrees": agree,
            "plan_invests_the_maximum": at_max / len(worlds),
            "slack_min_median_max": [min(slacks), median(slacks), max(slacks)],
        }
        sweep += [{"family": family, "drain": d, "worlds": len(worlds),
                   "failures": failed[d], "failure_rate": failed[d] / len(worlds)} for d in DRAINS]

    with (OUT / "drain_sweep.csv").open("w", newline="\n", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sweep[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(sweep)
    with (OUT / "study_world_slack.csv").open("w", newline="\n", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["set", "family", "seed", "slack", "failed_at_15"])
        w.writerows([a, b, c, repr(s), int(out[15.0])] for a, b, c, s, out in study)
    (OUT / "failure_rule.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    for r in sweep:
        print(f"{r['family']:9s} drain {r['drain']:5.1f}   {100 * r['failure_rate']:5.1f}% fail")


if __name__ == "__main__":
    main()
