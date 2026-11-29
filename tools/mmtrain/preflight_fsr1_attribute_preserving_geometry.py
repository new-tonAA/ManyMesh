#!/usr/bin/env python3
"""Regenerate the five frozen FSR1 probe sets with complete OBJ attributes."""

import hashlib
import json
from pathlib import Path

import numpy as np

from obj_position_preserving_attributes import _parse_geometry, serialize_obj_positions

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_PREFLIGHT_20261128_PROTOCOL.md"
OLD_PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_FEASIBILITY_20261128_PROTOCOL.md"
OLD_PROBE_PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_PROBE_SPAN_UPDATE_DIAGNOSTIC_20261128_PROTOCOL.md"
OLD_PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json"
OLD_DERIVATIVE = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_DERIVATIVE_GATE.json"
OLD_TRAINING = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_TRAINING_GATE_V2.json"
OLD_PROBE_SPAN = ROOT / "tools/mmtrain/filament_fsr1_probe_span_update_diagnostic_20261128.json"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_preflight_20261128_V2.json"
OLD_GEOMETRY = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/directions"
OUT = ROOT / "out/fsr1-attribute-preserving-preflight-20261128-v2"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
BENCH_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
NORMAL_FLOOR, NORMAL_MARGIN = 0.20, 1e-6
MAX_DISPLACEMENT_OVER_RADIUS, MIN_EPSILON_OVER_RADIUS = 0.001001, 0.0001


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def min_normal_ratio(base, moved, faces):
    n0 = np.cross(base[faces[:, 1]] - base[faces[:, 0]],
                  base[faces[:, 2]] - base[faces[:, 0]])
    n1 = np.cross(moved[faces[:, 1]] - moved[faces[:, 0]],
                  moved[faces[:, 2]] - moved[faces[:, 0]])
    den = np.linalg.norm(n0, axis=1) * np.linalg.norm(n1, axis=1)
    return float(np.min(np.einsum("ij,ij->i", n0, n1) / np.maximum(den, 1e-30)))


def audit(template_positions, positions, faces, locked, radius):
    if positions.shape != template_positions.shape or not np.isfinite(positions).all():
        raise ValueError("invalid serialized positions")
    if not np.array_equal(positions[locked], template_positions[locked]):
        raise ValueError("locked coordinate changed")
    displacement = np.linalg.norm(positions - template_positions, axis=1)
    ratio = min_normal_ratio(template_positions, positions, faces)
    maximum = float(displacement.max())
    if maximum / radius > MAX_DISPLACEMENT_OVER_RADIUS:
        raise ValueError(f"displacement cap failed: {maximum / radius}")
    if ratio < NORMAL_FLOOR + NORMAL_MARGIN:
        raise ValueError(f"normal floor failed: {ratio}")
    return maximum / radius, ratio


def main():
    if RECEIPT.exists() or OUT.exists():
        raise FileExistsError("refusing to overwrite corrected preflight artifacts")
    old = json.loads(OLD_PREFLIGHT.read_text(encoding="utf-8"))
    old_derivative = json.loads(OLD_DERIVATIVE.read_text(encoding="utf-8"))
    old_training = json.loads(OLD_TRAINING.read_text(encoding="utf-8"))
    old_probe_span = json.loads(OLD_PROBE_SPAN.read_text(encoding="utf-8"))
    old_protocol_sha = sha(OLD_PROTOCOL)
    for rec in (old, old_derivative, old_training):
        if rec.get("protocol_sha256") != old_protocol_sha:
            raise ValueError("historical receipt no longer binds to original frozen protocol")
    if (old_probe_span.get("protocol_sha256") != sha(OLD_PROBE_PROTOCOL) or
            old_probe_span.get("preflight_sha256") != sha(OLD_PREFLIGHT) or
            old_probe_span.get("derivative_sha256") != sha(OLD_DERIVATIVE) or
            old_probe_span.get("prior_training_gate_sha256") != sha(OLD_TRAINING)):
        raise ValueError("historical probe-span receipt does not bind to its original prerequisites")
    if old.get("status") != "geometry_preflight_pass" or old_derivative.get("status") != "derivative_gate_pass":
        raise ValueError("expected historical geometry and derivative receipts")
    if old_training.get("status") != "training_gate_fail" or old_probe_span.get("status") != "probe_span_gate_fail":
        raise ValueError("expected historical training and diagnostic receipts")
    renderer_hash = old_derivative.get("renderer_binary_sha256")
    if renderer_hash != BENCH_SHA:
        raise ValueError("historical renderer binary differs from pinned build")
    receipt = {"schema": 1, "status": "preflight_running",
               "protocol_sha256": sha(PROTOCOL), "runner_sha256": sha(Path(__file__)),
               "serializer_sha256": sha(ROOT / "tools/mmtrain/obj_position_preserving_attributes.py"),
               "old_protocol_sha256": old_protocol_sha,
               "old_preflight_sha256": sha(OLD_PREFLIGHT), "old_derivative_sha256": sha(OLD_DERIVATIVE),
               "old_training_sha256": sha(OLD_TRAINING), "old_probe_span_sha256": sha(OLD_PROBE_SPAN),
               "renderer_binary_sha256": renderer_hash, "arms": {}, "decision": None}
    OUT.mkdir(parents=True, exist_ok=False)
    all_pass = True
    for arm in old["arms"]:
        key = arm["key"]
        base_obj = ROOT / arm["mesh"]
        template_lines, template_positions, template_faces, face_tokens, normal_count = _parse_geometry(base_obj)
        archive = np.load(OLD_GEOMETRY / key / "frozen_directions.npz", allow_pickle=False)
        directions = archive["directions"].astype(np.float64)
        epsilons = archive["epsilons"].astype(np.float64)
        faces = archive["faces"].astype(np.int64)
        locked = archive["locked_mask"].astype(bool)
        if not np.array_equal(faces, template_faces):
            raise ValueError(f"frozen face order differs from template: {key}")
        frozen_delta = float(np.max(np.abs(archive["base_positions"] - template_positions)))
        if frozen_delta > 1e-9:
            raise ValueError(f"frozen base differs from original OBJ by {frozen_delta}: {key}")
        if len(directions) != 32 or len(epsilons) != 32:
            raise ValueError(f"wrong direction count: {key}")
        rows, variant_hashes = [], {}
        for i, (direction, epsilon) in enumerate(zip(directions, epsilons)):
            radius = float(arm["source_radius"])
            trial_dir = OUT / "geometry_trials" / key

            def test_pair(scale, folder):
                measurements = {}
                for sign, scalar in (("minus", -1.0), ("plus", 1.0)):
                    positions = template_positions + scalar * float(scale) * direction
                    path = folder / f"direction_{i:02d}_{sign}.obj"
                    serialize_obj_positions(base_obj, path, positions, faces)
                    _, saved_positions, saved_faces, _, _ = _parse_geometry(path)
                    if not np.array_equal(saved_faces, faces):
                        raise ValueError(f"face order changed after serialization: {key}/{i}/{sign}")
                    max_disp, normal_ratio = audit(template_positions, saved_positions, faces, locked, radius)
                    measurements[sign] = {"max_displacement_over_radius": max_disp,
                                          "minimum_oriented_normal_ratio": normal_ratio}
                return measurements

            try:
                test_pair(float(epsilon), trial_dir)
                adjusted_epsilon, search_trials = float(epsilon), 1
            except ValueError as initial_error:
                low, high = 0.0, float(epsilon)
                search_trials = 0
                for _ in range(40):
                    middle = 0.5 * (low + high)
                    try:
                        test_pair(middle, trial_dir / "bracket")
                        low = middle
                    except ValueError:
                        high = middle
                    search_trials += 1
                if low / radius < MIN_EPSILON_OVER_RADIUS:
                    raise ValueError(f"no robust symmetric epsilon for {key} direction {i}; {initial_error}")
                adjusted_epsilon = low

            final_signs = {}
            for sign, scalar in (("minus", -1.0), ("plus", 1.0)):
                positions = template_positions + scalar * adjusted_epsilon * direction
                path = OUT / "variants" / key / f"direction_{i:02d}_{sign}.obj"
                attrs = serialize_obj_positions(base_obj, path, positions, faces)
                _, saved_positions, saved_faces, _, _ = _parse_geometry(path)
                if not np.array_equal(saved_faces, faces):
                    raise ValueError(f"final face order changed: {key}/{i}/{sign}")
                max_disp, normal_ratio = audit(template_positions, saved_positions, faces, locked, radius)
                row = {"max_displacement_over_radius": max_disp,
                       "minimum_oriented_normal_ratio": normal_ratio,
                       "mesh": path.relative_to(ROOT).as_posix(),
                       "mesh_sha256": sha(path), "attributes": attrs}
                final_signs[sign] = row
                variant_hashes[path.relative_to(ROOT).as_posix()] = row["mesh_sha256"]
            rows.append({"index": i, "original_epsilon": float(epsilon),
                         "adjusted_epsilon": adjusted_epsilon,
                         "adjusted_epsilon_over_radius": adjusted_epsilon / radius,
                         "geometry_search_trials": search_trials, "pair_pass": True,
                         "minus": final_signs["minus"], "plus": final_signs["plus"]})
        passed = all(row["pair_pass"] for row in rows)
        all_pass &= passed
        receipt["arms"][key] = {
            "asset": arm["asset"], "method": arm["method"], "base_mesh": arm["mesh"],
            "base_mesh_sha256": sha(base_obj), "template_positions_sha256": hashlib.sha256(template_positions.tobytes()).hexdigest(),
            "face_count": int(len(faces)), "vertex_count": int(len(template_positions)),
            "locked_vertex_count": int(locked.sum()), "normal_record_count": normal_count,
            "frozen_base_max_abs_delta": frozen_delta, "direction_count": len(rows),
            "all_pairs_pass": bool(passed), "directions": rows, "variant_hashes": variant_hashes,
        }
        tmp = RECEIPT.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8", newline="\n")
        tmp.replace(RECEIPT)
        print(f"{key}: 32/32 attribute-preserving pairs pass={passed} normals={normal_count}", flush=True)
    receipt["status"] = "attribute_preserving_geometry_pass" if all_pass else "attribute_preserving_geometry_fail"
    receipt["decision"] = "advance_to_fresh_paired_capture_gate" if all_pass else "stop_before_rendering"
    receipt["rendered_images"] = False
    receipt["views_read"] = []
    tmp = RECEIPT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    tmp.replace(RECEIPT)
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"]}, indent=2))


if __name__ == "__main__":
    main()
