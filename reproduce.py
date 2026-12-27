"""Check every number in the paper from the original code.

    python reproduce.py

The original scripts run on temporary copies, so nothing in this repository is
changed. Exits with status 1 if any check fails.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEV = ROOT / "experiments" / "development"
HOLDOUT = ROOT / "experiments" / "holdout"
FOLLOWUP = ROOT / "experiments" / "followup"
FROZEN_ZIP = ROOT / "archives" / "CleanCredit_v1_frozen_PRE_RUN.zip"

failures = 0


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"   {detail}" if detail else ""))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def file_sha256(path):
    return sha256(Path(path).read_bytes())


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run(folder, script):
    """Run one of the original scripts inside a temporary copy of its folder."""
    env = {k: v for k, v in os.environ.items() if k != "PYTHONSAFEPATH"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run([sys.executable, script], cwd=folder, env=env,
                          capture_output=True, text=True)
    if done.returncode:
        print(done.stdout[-2000:], done.stderr[-2000:])
        raise SystemExit(f"{script} stopped with an error")
    return done.stdout


def same_text(a, b):
    """Equal apart from line endings, which differ between Windows and Unix."""
    norm = lambda p: Path(p).read_bytes().replace(b"\r\n", b"\n")
    return norm(a) == norm(b)


def close(a, b, tol=1e-9):
    """Same structure, with every number within tol."""
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(close(a[k], b[k], tol) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return (math.isnan(a) and math.isnan(b)) or math.isclose(a, b, rel_tol=tol, abs_tol=tol)
    return a == b


def binomial_ci(k, n):
    """Exact 95% interval for a proportion (Clopper-Pearson), by bisection."""
    def tail(p, lo, hi):
        return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(lo, hi + 1))

    def solve(f):
        a, b = 0.0, 1.0
        for _ in range(80):
            m = (a + b) / 2
            a, b = (m, b) if f(m) else (a, m)
        return (a + b) / 2

    low = 0.0 if k == 0 else solve(lambda p: tail(p, k, n) < 0.025)
    high = 1.0 if k == n else solve(lambda p: tail(p, 0, k) > 0.025)
    return low, high


def files_are_original():
    print("\n1. Files match the hashes recorded in September 2026")
    recorded = (ROOT / "archives" / "SHA256SUMS").read_text().split()[0]
    check("frozen package", file_sha256(FROZEN_ZIP) == recorded)
    with zipfile.ZipFile(FROZEN_ZIP) as z:
        same = [z.read(n) == (HOLDOUT / Path(n).name).read_bytes() for n in z.namelist()]
        check("holdout code is the frozen code", all(same), f"{sum(same)}/{len(same)} files")

    groups = [
        ("development files", DEV, load(DEV / "DEV_SOURCE_MANIFEST.json")),
        ("frozen files", HOLDOUT, load(HOLDOUT / "FREEZE_MANIFEST.json")["files"]),
        ("holdout results", HOLDOUT / "holdout_outputs", load(HOLDOUT / "HOLDOUT_OUTPUT_MANIFEST.json")["outputs"]),
        # The original archive also held one compiled Python cache file, left out here.
        ("follow-up files", FOLLOWUP, {f["path"]: f for f in load(FOLLOWUP / "FINAL_MANIFEST_SHA256.json")["files"]
                                       if not f["path"].endswith(".pyc")}),
    ]
    for name, folder, listed in groups:
        good = sum(file_sha256(folder / f) == v["sha256"] for f, v in listed.items())
        check(name, good == len(listed), f"{good}/{len(listed)}")


def development(tmp):
    print("\n2. Development gates (40 worlds)")
    folder = tmp / "development"
    shutil.copytree(DEV, folder)
    result = json.loads(run(folder, "stakes_gate.py"))
    check("all five gates pass", result["all_gates_pass"])


def holdout(tmp):
    print("\n3. The 20-world holdout in the paper")
    folder = tmp / "holdout"
    shutil.copytree(HOLDOUT, folder, ignore=shutil.ignore_patterns("holdout_outputs"))
    run(folder, "holdout_runner.py")
    for f in ("holdout_summary.json", "holdout_world_results.csv"):
        check(f"{f} is identical", same_text(folder / "holdout_outputs" / f, HOLDOUT / "holdout_outputs" / f))

    s = load(folder / "holdout_outputs" / "holdout_summary.json")
    with (folder / "holdout_outputs" / "holdout_world_results.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    lost = sum(int(r["nominal_trap_recession_default"]) for r in rows)
    lo, hi = s["paired_degradation_contrast_bootstrap_95_ci"]
    plo, phi = binomial_ci(lost, len(rows))
    paper = [
        ("worlds", len(rows), "20"),
        ("minimum-cash worlds", sum(r["covenant_type"] == "min_cash" for r in rows), "19"),
        ("plans that fail under the drain", lost, "14"),
        ("95% interval for that rate", f"{100 * plo:.1f}-{100 * phi:.1f}%", "45.7-88.1%"),
        ("failures with the credit line cut", sum(int(r["nominal_line_recession_default"]) for r in rows), "0"),
        ("failures of the best stressed plan", sum(int(r["true_trap_recession_default"]) for r in rows), "0"),
        ("mean value lost", f"{s['mean_paired_degradation_contrast']:.2f}", "13.80"),
        ("95% interval for value lost", f"{lo:.2f}-{hi:.2f}", "10.22-17.35"),
        ("share of achievable value", f"{s['mean_nominal_score_cash_trap']:.1f}%", "51.3%"),
        ("same, with a 15-unit buffer", f"{s['mean_buffer_score_cash_trap']:.1f}%", "79.8%"),
        ("cost of the buffer", f"{s['mean_buffer_in_class_cost']:.2f}", "6.85"),
        ("failures with the buffer", sum(int(r["buffer_trap_recession_default"]) for r in rows), "0"),
        ("worlds where the drain costs value", sum(float(r["paired_degradation_contrast"]) > 0 for r in rows), "20"),
        ("P1 and P2", "met" if s["primary_P1_boundary_moving_degradation_pass"]
         and s["primary_P2_feasibility_failure_separation_pass"] else "not met", "met"),
    ]
    for name, got, printed in paper:
        check(name, str(got) == printed, f"{got}" if str(got) == printed else f"got {got}, paper says {printed}")


def followup(tmp):
    print("\n4. The 40-world follow-up")
    folder = tmp / "followup"
    shutil.copytree(FOLLOWUP, folder, ignore=shutil.ignore_patterns("results", "accepted_worlds*", "candidate_audit*",
                                                                    "SEED_SELECTION*"))
    run(folder, "prepare_seeds.py")
    for f in ("accepted_worlds_nominal_only.json", "candidate_audit_nominal_only.csv"):
        check(f"{f} is identical", same_text(folder / "pre_outcome" / f, FOLLOWUP / "pre_outcome" / f))
    # Windows writes the JSON with different line endings, which changes its hash but not its content.
    manifest = load(folder / "pre_outcome" / "SEED_SELECTION_MANIFEST.json")
    accepted = (folder / "pre_outcome" / "accepted_worlds_nominal_only.json").read_bytes()
    manifest["accepted_worlds_sha256"] = sha256(accepted.replace(b"\r\n", b"\n"))
    check("SEED_SELECTION_MANIFEST.json agrees", manifest == load(FOLLOWUP / "pre_outcome" / "SEED_SELECTION_MANIFEST.json"))
    # The runner compares hashes of the frozen selection, so give it the original line endings.
    shutil.copy(FOLLOWUP / "pre_outcome" / "accepted_worlds_nominal_only.json", folder / "pre_outcome")
    run(folder, "execute_followup.py")
    check("world_level_outcomes.csv is identical",
          same_text(folder / "results" / "world_level_outcomes.csv", FOLLOWUP / "results" / "world_level_outcomes.csv"))
    try:
        import scipy  # noqa: F401
    except ImportError:
        check("summary", False, "needs SciPy: pip install -r requirements.txt")
        return
    run(folder, "analyze_followup.py")
    new, old = load(folder / "results" / "summary.json"), load(FOLLOWUP / "results" / "summary.json")
    check("summary.json agrees to 1e-9", close(new, old))
    for family, label in (("min_cash", "minimum-cash"), ("leverage", "leverage-style")):
        counts = [r["failure_count"] for r in new["summary"] if r["family"] == family]
        print(f"        {label:15s} failures at drains of 5, 10, 15, 20: " + ", ".join(f"{c}/20" for c in counts))


def seeds_are_separate():
    print("\n5. The three sets of worlds do not overlap")
    holdout_seeds = set(load(HOLDOUT / "holdout_outputs" / "holdout_summary.json")["accepted_base_seeds"])
    follow = {w["seed"] for w in load(FOLLOWUP / "pre_outcome" / "accepted_worlds_nominal_only.json")["accepted"]}
    dev = set(range(4000, 4292))
    check("no shared seeds", not (holdout_seeds & follow or holdout_seeds & dev or follow & dev))


def failure_rule():
    print("\n6. The failure rule (added after acceptance)")
    sys.path.insert(0, str(ROOT / "analysis"))
    sys.dont_write_bytecode = True
    import failure_rule as fr
    agree = [(s > d) != failed for _, _, _, s, out in fr.study_worlds() for d, failed in out.items()]
    check("agrees with the simulator on the study worlds", all(agree), f"{sum(agree)}/{len(agree)}")


def main():
    files_are_original()
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        development(tmp)
        holdout(tmp)
        followup(tmp)
    seeds_are_separate()
    failure_rule()
    print("\nEverything reproduces." if not failures else f"\n{failures} check(s) failed.")
    sys.exit(bool(failures))


if __name__ == "__main__":
    main()
