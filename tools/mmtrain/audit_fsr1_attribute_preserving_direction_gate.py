#!/usr/bin/env python3
"""Independently verify FSR1 directional-gate receipts using NumPy only."""

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_PROTOCOL_20261129.md"
RUNNER = ROOT / "tools/mmtrain/capture_fsr1_attribute_preserving_direction_gate.py"
GEOMETRY = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_preflight_20261128_V2.json"
BASE = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_base_capture_20261129.json"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_20261129.json"
AUDIT = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_AUDIT_20261129.json"
RHO_MIN, LOWER_MIN, SIGN_MIN = 0.50, 0.0, 0.70


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(path)


def average_ranks(values):
    values = np.asarray(values)
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=np.float64)
    begin = 0
    while begin < len(values):
        end = begin + 1
        while end < len(values) and values[order[end]] == values[order[begin]]:
            end += 1
        ranks[order[begin:end]] = (begin + 1 + end) / 2.0
        begin = end
    return ranks


def spearman(x, y):
    a, b = average_ranks(x), average_ranks(y)
    a -= a.mean()
    b -= b.mean()
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / denom) if denom else float("nan")


def verify_capture(record, label):
    if len(record.get("frames", [])) != 12 or len(record.get("frame_sha256", [])) != 12:
        raise ValueError(f"wrong frame count: {label}")
    if sha(record["camera_file"]) != record["camera_sha256"]:
        raise ValueError(f"camera hash mismatch: {label}")
    for frame, expected in zip(record["frames"], record["frame_sha256"]):
        if sha(frame) != expected:
            raise ValueError(f"frame hash mismatch: {label}: {frame}")


def main():
    if AUDIT.exists():
        raise FileExistsError(f"refusing to overwrite {AUDIT}")
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    geometry = json.loads(GEOMETRY.read_text(encoding="utf-8"))
    base = json.loads(BASE.read_text(encoding="utf-8"))
    if receipt.get("status") != "derivative_gate_fail":
        raise ValueError("expected completed fail receipt")
    if receipt.get("protocol_sha256") != sha(PROTOCOL) or receipt.get("runner_sha256") != sha(RUNNER):
        raise ValueError("protocol or runner hash mismatch")
    if receipt.get("geometry_receipt_sha256") != sha(GEOMETRY):
        raise ValueError("geometry receipt hash mismatch")
    if receipt.get("base_parity_receipt_sha256") != sha(BASE) or base.get("status") != "fresh_base_parity_pass":
        raise ValueError("fresh base receipt mismatch")
    if geometry.get("status") != "attribute_preserving_geometry_pass":
        raise ValueError("geometry gate was not passed")
    if receipt.get("renderer_binary_sha256") != base.get("renderer_binary_sha256"):
        raise ValueError("renderer hashes differ")
    if receipt.get("training_views") != list(range(8)) or receipt.get("nontraining_views_used_for_statistics") != []:
        raise ValueError("training-view boundary mismatch")
    if len(receipt.get("captures", {})) != 640:
        raise ValueError("expected 640 signed input/output captures")
    for key, capture in receipt["captures"].items():
        verify_capture(capture, key)

    arms = {}
    rng_seed = int(receipt["bootstrap_seed"])
    bootstrap_count = int(receipt["bootstrap_samples"])
    for key, result in receipt["arm_results"].items():
        directions = result.get("directions", [])
        if len(directions) != 32:
            raise ValueError(f"wrong direction count: {key}")
        if any([row["view"] for row in d["views_0_7"]] != list(range(8)) for d in directions):
            raise ValueError(f"unexpected metric views: {key}")
        predicted = np.asarray([d["training_predicted_derivative"] for d in directions], dtype=np.float64)
        actual = np.asarray([d["training_actual_derivative"] for d in directions], dtype=np.float64)
        if not np.isfinite(predicted).all() or not np.isfinite(actual).all():
            raise ValueError(f"non-finite derivatives: {key}")
        rho = spearman(predicted, actual)
        sign = float(np.mean(np.sign(predicted) == np.sign(actual)))
        rng = np.random.default_rng(rng_seed)
        values = np.empty(bootstrap_count, dtype=np.float64)
        for i in range(bootstrap_count):
            indices = rng.integers(0, len(predicted), size=len(predicted))
            value = spearman(predicted[indices], actual[indices])
            values[i] = value if np.isfinite(value) else -1.0
        lower = float(np.quantile(values, 0.025))
        if abs(rho - result["spearman_rho"]) > 1e-12:
            raise ValueError(f"Spearman mismatch: {key}")
        if abs(sign - result["sign_agreement"]) > 1e-12:
            raise ValueError(f"sign mismatch: {key}")
        if abs(lower - result["bootstrap_rho_95_lower"]) > 1e-12:
            raise ValueError(f"bootstrap mismatch: {key}")
        passed = rho >= RHO_MIN and lower > LOWER_MIN and sign >= SIGN_MIN
        if passed != result["passes_gate"]:
            raise ValueError(f"gate decision mismatch: {key}")
        arms[key] = {"direction_count": len(directions), "spearman_rho": rho,
                     "bootstrap_rho_95_lower": lower, "sign_agreement": sign,
                     "passes_gate": passed,
                     "max_abs_delta_vs_runner": max(abs(rho - result["spearman_rho"]),
                         abs(lower - result["bootstrap_rho_95_lower"]), abs(sign - result["sign_agreement"]))}

    all_pass = len(arms) == 5 and all(row["passes_gate"] for row in arms.values())
    if all_pass:
        raise ValueError("audit expected the frozen all-arm failure")
    audit = {"schema": 1, "status": "independent_numpy_audit_pass",
             "decision": "stop_before_optimizer_update", "runner_receipt_sha256": sha(RECEIPT),
             "audit_runner_sha256": sha(Path(__file__)), "protocol_sha256": sha(PROTOCOL),
             "geometry_receipt_sha256": sha(GEOMETRY), "base_capture_receipt_sha256": sha(BASE),
             "verified_capture_count": len(receipt["captures"]), "verified_frame_count": 640 * 12,
             "training_views": list(range(8)), "nontraining_views_used": [],
             "statistic_implementation": "NumPy stable average ranks and Pearson correlation; no SciPy dependency",
             "bootstrap_seed": rng_seed, "bootstrap_samples": bootstrap_count,
             "thresholds": {"rho_min": RHO_MIN, "bootstrap_lower_strict_min": LOWER_MIN,
                            "sign_agreement_min": SIGN_MIN}, "arms": arms}
    write_json(AUDIT, audit)
    print(json.dumps({"status": audit["status"], "decision": audit["decision"],
                      "arms": {k: {"rho": v["spearman_rho"], "lower": v["bootstrap_rho_95_lower"],
                                  "sign": v["sign_agreement"], "pass": v["passes_gate"]}
                               for k, v in arms.items()}}, indent=2))


if __name__ == "__main__":
    main()
