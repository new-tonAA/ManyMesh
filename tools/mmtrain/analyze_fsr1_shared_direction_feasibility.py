#!/usr/bin/env python3
"""Audit joint training feasibility in the frozen FSR1 direction pool."""

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "out/fsr1-random-feasible-search-20261128-v3/result.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_SHARED_DIRECTION_FEASIBILITY_20261128_PROTOCOL.md"
OUTPUT = ROOT / "out/fsr1-random-feasible-search-20261128-v3/shared_direction_train_feasibility.json"
ARMS = ("mmlg_0.25", "mmlg_0.50", "mmlg_0.75")
EXPECTED_DIRECTIONS = (0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite {OUTPUT}")
    result = json.loads(INPUT.read_text(encoding="utf-8"))
    if result.get("status") != "completed_heldout_development_screen":
        raise ValueError("source screen is not complete")
    if result.get("decision") != "close_direct_search_screen":
        raise ValueError("source screen disposition changed")
    if result.get("heldout_images_read") is not True:
        raise ValueError("source screen does not record its held-out gate")

    baselines = result["baseline_actual_fsr_training_mse"]
    arms = result["candidate_selection"]
    candidate_sets = []
    for arm in ARMS:
        rows = arms[arm]["training_losses"]
        if len(rows) != 32:
            raise ValueError(f"{arm}: expected 32 signed candidates")
        keys = [(int(row["direction"]), row["sign"]) for row in rows]
        if [direction for direction, sign in keys[::2]] != list(EXPECTED_DIRECTIONS):
            raise ValueError(f"{arm}: serialized-valid directions changed")
        if any(keys[index][1:] != ("plus",) or
               keys[index + 1] != (keys[index][0], "minus")
               for index in range(0, len(keys), 2)):
            raise ValueError(f"{arm}: direction/sign ordering changed")
        candidate_sets.append((keys, rows))

    reference_keys = candidate_sets[0][0]
    if any(keys != reference_keys for keys, _ in candidate_sets[1:]):
        raise ValueError("MMLG cuts do not share the same candidate direction set")

    candidates = []
    for index, key in enumerate(reference_keys):
        changes = {}
        for arm, (_, rows) in zip(ARMS, candidate_sets):
            baseline = float(baselines[arm])
            candidate = float(rows[index]["training_mse"])
            if baseline <= 0:
                raise ValueError(f"invalid training baseline for {arm}")
            changes[arm] = (candidate - baseline) / baseline
        candidates.append({
            "direction": key[0],
            "sign": key[1],
            "relative_training_loss_delta": changes,
            "worst_relative_delta": max(changes.values()),
            "mean_relative_delta": sum(changes.values()) / len(changes),
            "strict_descent_all_cuts": all(value < 0 for value in changes.values()),
        })

    feasible = [row for row in candidates if row["strict_descent_all_cuts"]]
    ranked = sorted(candidates, key=lambda row: (
        row["worst_relative_delta"], row["mean_relative_delta"],
        row["direction"], row["sign"]))
    frozen_choice = result["shared_mmlg_choice"]
    minimax = ranked[0]
    output = {
        "schema": 1,
        "status": "completed_training_only_reanalysis",
        "interpretation": "finite-pool training feasibility only; the completed held-out quality gate remains failed",
        "input_sha256": sha256(INPUT),
        "protocol_sha256": sha256(PROTOCOL),
        "analyzer_sha256": sha256(__file__),
        "read_fields": [
            "baseline_actual_fsr_training_mse",
            "candidate_selection.mmlg_*.training_losses",
            "shared_mmlg_choice",
        ],
        "heldout_images_or_metrics_read": False,
        "arm_order": list(ARMS),
        "candidate_count": len(candidates),
        "joint_strict_training_descent_count": len(feasible),
        "joint_strict_training_descent_fraction": len(feasible) / len(candidates),
        "frozen_mean_loss_choice": frozen_choice,
        "minimax_worst_relative_loss_choice": {
            "direction": minimax["direction"],
            "sign": minimax["sign"],
            "relative_training_loss_delta": minimax["relative_training_loss_delta"],
            "worst_relative_delta": minimax["worst_relative_delta"],
            "mean_relative_delta": minimax["mean_relative_delta"],
            "strict_descent_all_cuts": minimax["strict_descent_all_cuts"],
        },
        "minimax_matches_frozen_choice": (
            minimax["direction"] == frozen_choice["direction"] and
            minimax["sign"] == frozen_choice["sign"]),
        "best_joint_descent_candidates": [row for row in ranked if row["strict_descent_all_cuts"]][:8],
        "limits": [
            "single previously used training asset and finite pre-generated direction pool",
            "no new geometry was rendered or quality-scored",
            "this cannot restore the failed held-out gate or authorize confirmation scoring",
        ],
    }
    OUTPUT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": output["status"],
        "candidate_count": len(candidates),
        "joint_strict_training_descent_count": len(feasible),
        "frozen_mean_loss_choice": frozen_choice,
        "minimax_choice": output["minimax_worst_relative_loss_choice"],
        "receipt": OUTPUT.relative_to(ROOT).as_posix(),
    }, indent=2))


if __name__ == "__main__":
    main()
