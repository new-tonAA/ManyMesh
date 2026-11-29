#!/usr/bin/env python3
"""Compare current-binary base FSR renders with the frozen replay."""

import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
NEW = ROOT / "out/filament-fsr1-build-provenance-20261128/retry1"
OLD = ROOT / "out/filament-fsr1-quality-640x360-replay-20261128/crystalline_iceplant/distance_3.3r/manymesh_fsr1"
CPU = ROOT / "out/fsr1-mobile-forward-preflight-20261128/cpu_forward_postprocessed"
OUT = ROOT / "tools/mmtrain/filament_fsr1_build_provenance_20261128.json"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def poses(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        f = line.split()
        if f and f[0].isdigit():
            rows.append(" ".join(f[:8]))
    return rows


def image(path):
    with Image.open(path) as im:
        if im.size != (640, 360):
            raise ValueError(f"unexpected image size {im.size}: {path}")
        return np.asarray(im.convert("RGB"), dtype=np.float64) / 255.0


def main():
    if poses(NEW / "cameras.txt") != poses(OLD / "cameras.txt"):
        raise ValueError("camera pose mismatch")
    rows = []
    cpu_primal_rows = []
    for view in range(12):
        new_path = NEW / f"frame_v{view:02d}.png"
        old_path = OLD / f"frame_v{view:02d}.png"
        cpu_path = CPU / f"frame_v{view:02d}.png"
        a, b = image(new_path), image(old_path)
        mse = float(np.mean((a - b) ** 2))
        corr = float(np.corrcoef(a.reshape(-1), b.reshape(-1))[0, 1])
        rows.append({"view": view, "byte_identical": digest(new_path) == digest(old_path),
                     "rmse": math.sqrt(mse), "pearson_rgb": corr,
                     "current_sha256": digest(new_path), "replay_sha256": digest(old_path)})
        c = image(cpu_path)
        cpu_mse = float(np.mean((a - c) ** 2))
        cpu_primal_rows.append({"view": view, "rmse": math.sqrt(cpu_mse),
                                "pearson_rgb": float(np.corrcoef(a.reshape(-1), c.reshape(-1))[0, 1])})
    output = {"status": "complete", "current_binary_sha256": digest(Path("/root/ManyMesh-build/samples/mm_bench")),
              "current_workspace_revision": "825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d",
              "wsl_build_checkout_revision": "21cef5a92739edd6d1d751417a2c20efe4ec2a2d",
              "camera_pose_match": True, "view_count": len(rows),
              "byte_identical_views": sum(r["byte_identical"] for r in rows),
              "mean_rmse": float(np.mean([r["rmse"] for r in rows])),
              "max_rmse": float(np.max([r["rmse"] for r in rows])),
              "mean_pearson_rgb": float(np.mean([r["pearson_rgb"] for r in rows])),
              "cpu_forward_primal_against_current_binary": {
                  "mean_rmse": float(np.mean([r["rmse"] for r in cpu_primal_rows])),
                  "max_rmse": float(np.max([r["rmse"] for r in cpu_primal_rows])),
                  "mean_pearson_rgb": float(np.mean([r["pearson_rgb"] for r in cpu_primal_rows])),
                  "views": cpu_primal_rows},
              "views": rows,
              "source_identity_limit": "Relevant mm_bench.cpp, FSR shader/material, and PostProcessManager.cpp hashes match the Windows workspace. Full commit comparison was unavailable: the WSL checkout lacks the workspace commit object. Git's local http.proxy is http://127.0.0.1:7890, while the attempted GitHub fetch reported a route via 127.0.0.1:9; no URL-specific proxy or proxy environment variable was found, so the route discrepancy remains unresolved.",
              "invalid_first_capture": "out/filament-fsr1-build-provenance-20261128/frame*.png; output directory was absent, so the camera list and several PNG streams failed. Excluded.",
              "valid_capture_dir": str(NEW.relative_to(ROOT))}
    OUT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps({k: output[k] for k in
                      ("status", "view_count", "byte_identical_views", "mean_rmse",
                       "max_rmse", "mean_pearson_rgb", "camera_pose_match",
                       "cpu_forward_primal_against_current_binary")}, indent=2))


if __name__ == "__main__":
    main()
