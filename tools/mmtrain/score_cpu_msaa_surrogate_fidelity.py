#!/usr/bin/env python3
"""Score the frozen CPU-gradient versus D3D12 finite-difference diagnostic."""

import argparse
import hashlib
import json
from pathlib import Path
import importlib.metadata

import numpy as np
from scipy.stats import spearmanr


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu", type=Path, required=True)
    parser.add_argument("--gpu", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    cpu = json.loads(args.cpu.read_text(encoding="utf-8"))
    gpu = json.loads(args.gpu.read_text(encoding="utf-8"))
    for key in ("source_sha256", "geometry_sha256", "prior_receipt_sha256",
                "direction_sha256", "protocol_sha256", "step_scan_sha256", "view_indices"):
        if cpu[key] != gpu[key]:
            raise ValueError(f"CPU and D3D12 receipts disagree on {key}")
    if cpu["protocol_sha256"] != digest(args.protocol):
        raise ValueError("Backend receipts do not match the supplied frozen protocol")
    if cpu["status"] != "cpu_gradient_complete" or gpu["status"] != "d3d12_finite_differences_complete":
        raise ValueError("Both backend runs must be complete before scoring")
    cpu_rows = cpu["directions"]
    gpu_rows = gpu["directions"]
    if len(cpu_rows) != 32 or len(gpu_rows) != 32:
        raise ValueError("Frozen sample requires exactly 32 directions per backend")
    if any(row["index"] != i for i, row in enumerate(cpu_rows)) or any(
            row["index"] != i for i, row in enumerate(gpu_rows)):
        raise ValueError("Direction ordering changed")
    if any(row["min_normal_ratio"] < 0.20 for row in gpu_rows):
        raise ValueError("A D3D12 perturbation violates the frozen normal floor")

    x = np.asarray([row["cpu_gradient_projection"] for row in cpu_rows], dtype=np.float64)
    y = np.asarray([row["gpu_directional_derivative"] for row in gpu_rows], dtype=np.float64)
    rho = float(spearmanr(x, y).statistic)
    sign_agreement = float(np.mean(np.sign(x) == np.sign(y)))
    rng = np.random.default_rng(20261128)
    bootstrap = []
    for _ in range(2000):
        index = rng.integers(0, len(x), size=len(x))
        value = spearmanr(x[index], y[index]).statistic
        if np.isfinite(value):
            bootstrap.append(float(value))
    lower, upper = (np.percentile(bootstrap, (2.5, 97.5)).tolist()
                    if len(bootstrap) >= 1000 else (None, None))
    passed = bool(rho >= 0.50 and sign_agreement >= 0.70 and
                  lower is not None and lower > 0.0)
    result = {
        "status": "scored", "decision": "advance_to_separately_frozen_optimizer_study"
                    if passed else "close_cpu_surrogate_route_under_tested_operator",
        "protocol": str(args.protocol), "protocol_sha256": digest(args.protocol),
        "cpu_receipt_sha256": digest(args.cpu), "d3d12_receipt_sha256": digest(args.gpu),
        "direction_sha256": cpu["direction_sha256"],
        "asset_scope": "one reused Thingi10K train asset; not generalization evidence",
        "directions_n": len(x), "view_indices": cpu["view_indices"],
        "spearman_rho": rho, "spearman_bootstrap_95_percentile_interval": [lower, upper],
        "bootstrap_resamples": len(bootstrap), "bootstrap_seed": 20261128,
        "derivative_sign_agreement": sign_agreement,
        "pass_thresholds": {"spearman_rho_min": 0.50,
                            "sign_agreement_min": 0.70,
                            "spearman_bootstrap_lower_min": 0.0},
        "eligible_directions": sum(row["min_normal_ratio"] >= 0.20 for row in gpu_rows),
        "all_per_direction": [{"index": i, "cpu_projection": float(x[i]),
                               "d3d12_central_difference": float(y[i]),
                               "sign_match": bool(np.sign(x[i]) == np.sign(y[i]))}
                              for i in range(len(x))],
        "package_versions": {"numpy": np.__version__,
                             "scipy": importlib.metadata.version("scipy")},
        "script_sha256": digest(Path(__file__)),
        "limits": ["one reused asset", "six correlated views",
                   "direction bootstrap is not asset-level uncertainty",
                   "no optimization or quality gain measured",
                   "not a mobile or SIGGRAPH contribution result"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "decision": result["decision"],
                      "spearman_rho": rho,
                      "bootstrap_95": [lower, upper],
                      "sign_agreement": sign_agreement}))


if __name__ == "__main__":
    main()
