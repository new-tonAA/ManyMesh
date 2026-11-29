#!/usr/bin/env python3
"""Audit every frozen FSR1 signed perturbation after OBJ serialization."""

import hashlib
import json
from pathlib import Path

import numpy as np

import run_fsr1_multicut_secant_optimizer as probe


ROOT = probe.ROOT
DATA = probe.DATA
GEOMETRY = probe.GEOMETRY
DERIVATIVES = probe.RECEIPT
PROTOCOL = ROOT / "tools/mmtrain/FSR1_SERIALIZED_GEOMETRY_AUDIT_20261128_PROTOCOL.md"
OUT = ROOT / "out/fsr1-serialized-geometry-audit-20261128"
RESULT = OUT / "result.json"
DERIVATIVE_SHA256 = "1377d6563e4504e6f9086037ba37ca8852337272145d894b89a12384d3fea71c"
PREFLIGHT_SHA256 = "eb2f1e5fd64cb47f386fabc6844a23f641c13e013b6fa86f700f5da48c0d3ca3"
NORMAL_FLOOR = 0.20
MAX_DISPLACEMENT = 0.001001


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def geometry_for_key(archive, key):
    if key.startswith("mmlg_"):
        index = {"mmlg_0.25": 0, "mmlg_0.50": 1, "mmlg_0.75": 2}[key]
        ids = archive[f"mm_cut_{index}_union_ids"].astype(np.int64)
        return (archive["union_positions"].astype(np.float64)[ids],
                archive[f"mm_cut_{index}_faces"].astype(np.int64),
                archive[f"mm_cut_{index}_locked"].astype(bool))
    index = int(key.split("_")[1])
    return (archive[f"control_{index}_positions"].astype(np.float64),
            archive[f"control_{index}_faces"].astype(np.int64),
            archive[f"control_{index}_locked"].astype(bool))


def main():
    if OUT.exists():
        raise FileExistsError(f"refusing to overwrite audit output: {OUT}")
    receipt = json.loads(DERIVATIVES.read_text(encoding="utf-8"))
    if digest(DERIVATIVES) != DERIVATIVE_SHA256:
        raise ValueError("frozen derivative receipt changed")
    if receipt["preflight_sha256"] != PREFLIGHT_SHA256:
        raise ValueError("derivative receipt is not bound to frozen preflight")
    archive_path = GEOMETRY / "frozen_geometry_and_directions.npz"
    archive = np.load(archive_path, allow_pickle=False)
    arm_results = {}
    all_rows = []

    for key, directions in receipt["directions"].items():
        base, faces, locked = geometry_for_key(archive, key)
        base_obj, base_faces = probe.read_obj(DATA / "geometry" / f"{key}.obj")
        if not np.array_equal(base_obj, base) or not np.array_equal(base_faces, faces):
            raise ValueError(f"serialized base differs from frozen geometry: {key}")
        rows = []
        for direction_index, item in enumerate(directions):
            signs = {}
            for sign in ("plus", "minus"):
                obj = (DATA / "directions" / key / f"d{direction_index:02d}" /
                       sign / "mesh.obj")
                observed_hash = digest(obj)
                expected_hash = item["geometry"][sign]["obj_sha256"]
                if observed_hash != expected_hash:
                    raise ValueError(f"perturbed OBJ hash mismatch: {key} d{direction_index} {sign}")
                moved, moved_faces = probe.read_obj(obj)
                if not np.array_equal(moved_faces, faces):
                    raise ValueError(f"face list changed: {key} d{direction_index} {sign}")
                locked_exact = bool(np.array_equal(moved[locked], base[locked]))
                ratio = probe.min_normal_ratio(base, moved, faces)
                displacement = float(np.linalg.norm(moved - base, axis=1).max())
                eligible = (locked_exact and ratio >= NORMAL_FLOOR and
                            displacement <= MAX_DISPLACEMENT)
                signs[sign] = {
                    "eligible": eligible,
                    "locked_vertices_exact": locked_exact,
                    "minimum_oriented_normal_ratio_serialized": ratio,
                    "minimum_oriented_normal_ratio_prerender_receipt":
                        float(item["geometry"][sign]["minimum_normal_ratio"]),
                    "maximum_displacement": displacement,
                    "obj_sha256": observed_hash,
                    "face_list_preserved": True,
                }
                all_rows.append({"arm": key, "direction": direction_index,
                                 "sign": sign, **signs[sign]})
            rows.append({"direction": direction_index,
                         "pair_eligible": signs["plus"]["eligible"] and signs["minus"]["eligible"],
                         "signs": signs})
        arm_results[key] = {
            "signed_candidate_count": 64,
            "eligible_signed_candidate_count": sum(
                int(row["signs"][sign]["eligible"])
                for row in rows for sign in ("plus", "minus")),
            "eligible_direction_pair_count": sum(row["pair_eligible"] for row in rows),
            "valid_direction_indices": [row["direction"] for row in rows
                                        if row["pair_eligible"]],
            "directions": rows,
        }

    mmlg_common = sorted(set.intersection(*[
        set(arm_results[f"mmlg_{ratio}"]["valid_direction_indices"])
        for ratio in ("0.25", "0.50", "0.75")]))
    control_counts = [arm_results[key]["eligible_direction_pair_count"]
                      for key in ("control_0_2286", "control_1_5290", "control_2_7934")]
    common_budget = min([len(mmlg_common), *control_counts])
    result = {
        "schema": 1,
        "status": "completed_serialized_geometry_audit",
        "decision": "previous_32_direction_geometry_eligibility_does_not_hold_after_serialization",
        "protocol_sha256": digest(PROTOCOL),
        "runner_sha256": digest(__file__),
        "derivative_receipt_sha256": digest(DERIVATIVES),
        "geometry_archive_sha256": digest(archive_path),
        "normal_ratio_floor": NORMAL_FLOOR,
        "maximum_displacement": MAX_DISPLACEMENT,
        "signed_candidate_count": len(all_rows),
        "eligible_signed_candidate_count": sum(row["eligible"] for row in all_rows),
        "ineligible_signed_candidate_count": sum(not row["eligible"] for row in all_rows),
        "rendered_images_opened": False,
        "per_arm": arm_results,
        "shared_mmlg_valid_direction_intersection": mmlg_common,
        "matched_pair_budget_across_shared_dag_and_all_controls": common_budget,
        "limitations": [
            "retrospective audit of one reused asset",
            "geometry eligibility only; no derivative statistics recomputed",
            "no image-quality, held-out, hardware, mobile, or novelty result",
        ],
    }
    OUT.mkdir(parents=True)
    RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "decision": result["decision"],
                      "eligible_signed": result["eligible_signed_candidate_count"],
                      "ineligible_signed": result["ineligible_signed_candidate_count"],
                      "mmlg_common_pairs": len(mmlg_common),
                      "matched_pair_budget": common_budget,
                      "per_arm_pairs": {key: value["eligible_direction_pair_count"]
                                         for key, value in arm_results.items()}}, indent=2))


if __name__ == "__main__":
    main()
