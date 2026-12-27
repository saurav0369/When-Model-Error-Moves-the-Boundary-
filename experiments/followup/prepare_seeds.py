from __future__ import annotations
import csv, hashlib, json, sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "source_anchor"
sys.path.insert(0, str(SRC))
from cleancredit_env import generate_candidate, in_target_population, exact_optimum, expected_value, simulate  # noqa

SOURCE_EXPECTED = "dad462fa21d10091a1f394f1206084600ec95b09146ef352fba7eb27ddeff7d8"
TARGET_PER_FAMILY = 20
MAX_K = 1_000_000
NAMESPACE = "CleanCredit-v2.1-source-anchored"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def derive_seed(family: str, k: int) -> int:
    d = hashlib.sha256(f"{NAMESPACE}|{family}|{k}".encode()).digest()
    return 1_000_000_000 + (int.from_bytes(d[:8], "big") % 1_000_000_000)


def nominal_audit(seed: int, family: str):
    world = generate_candidate(seed)
    row = {
        "candidate_index": None,
        "seed": seed,
        "requested_family": family,
        "generated_family": world.covenant_type,
        "family_match": int(world.covenant_type == family),
        "accepted": 0,
    }
    if world.covenant_type != family:
        return row, world

    nominal_value, nominal_plan = exact_optimum(world, "in_class")
    hold_value = expected_value(world, (0,0,0), "in_class")
    rec = simulate(world, nominal_plan, True, "in_class")
    accepted = in_target_population(world)
    if family == "min_cash":
        distance = rec["min_headroom"]
    else:
        distance = min(rec["min_cash"], rec["min_headroom"])
    row.update({
        "accepted": int(accepted),
        "nominal_plan": repr(nominal_plan),
        "nominal_value": nominal_value,
        "hold_value": hold_value,
        "nominal_minus_hold": nominal_value - hold_value,
        "nominal_recession_failure": int(rec["default"]),
        "nominal_recession_max_revolver": rec["max_revolver"],
        "nominal_recession_min_cash": rec["min_cash"],
        "nominal_recession_min_headroom": rec["min_headroom"],
        "nominal_boundary_distance": distance,
    })
    return row, world


def main():
    src_hash = sha256_file(SRC / "cleancredit_env.py")
    if src_hash != SOURCE_EXPECTED:
        raise RuntimeError(f"Source hash mismatch: {src_hash}")

    outdir = ROOT / "pre_outcome"
    outdir.mkdir(exist_ok=True)
    audit_rows = []
    accepted_rows = []

    for family in ("min_cash", "leverage"):
        n = 0
        seen_seeds = set()
        for k in range(MAX_K):
            seed = derive_seed(family, k)
            if seed in seen_seeds:
                continue
            seen_seeds.add(seed)
            row, world = nominal_audit(seed, family)
            row["candidate_index"] = k
            audit_rows.append(row)
            if row["accepted"]:
                accepted_rows.append({
                    "family": family,
                    "accepted_index_within_family": n,
                    "candidate_index": k,
                    "seed": seed,
                    "nominal_plan": row["nominal_plan"],
                    "nominal_boundary_distance": row["nominal_boundary_distance"],
                    "world": asdict(world),
                })
                n += 1
                if n == TARGET_PER_FAMILY:
                    break
        if n < TARGET_PER_FAMILY:
            raise RuntimeError(f"Could not collect {TARGET_PER_FAMILY} accepted {family} worlds")

    # Full candidate audit (nominal only)
    fields = sorted({k for r in audit_rows for k in r.keys()})
    with (outdir / "candidate_audit_nominal_only.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(audit_rows)

    with (outdir / "accepted_worlds_nominal_only.json").open("w", encoding="utf-8") as f:
        json.dump({
            "status": "ACCEPTED_SEEDS_FROZEN_BEFORE_INTERVENTION_OUTCOMES",
            "source_sha256": src_hash,
            "namespace": NAMESPACE,
            "n_total": len(accepted_rows),
            "n_by_family": {fam: sum(r["family"]==fam for r in accepted_rows) for fam in ("min_cash","leverage")},
            "accepted": accepted_rows,
        }, f, indent=2, sort_keys=True)

    manifest = {
        "source_sha256": src_hash,
        "candidate_audit_sha256": sha256_file(outdir / "candidate_audit_nominal_only.csv"),
        "accepted_worlds_sha256": sha256_file(outdir / "accepted_worlds_nominal_only.json"),
        "n_candidates_scanned": len(audit_rows),
        "n_accepted": len(accepted_rows),
    }
    with (outdir / "SEED_SELECTION_MANIFEST.json").open("w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    print(json.dumps(manifest, indent=2))

if __name__ == "__main__":
    main()
