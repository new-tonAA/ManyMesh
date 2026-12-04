#!/usr/bin/env python3
"""Audit normal records used by the GPU quality harness for a sidecar."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
from bench_quality_curve_gpu import load_ply  # noqa: E402


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--sidecar", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    source, source_indices = load_ply(args.source)
    sidecar, sidecar_indices = load_ply(args.sidecar)
    buckets = defaultdict(list)
    for index, position in enumerate(source[:, :3]):
        buckets[tuple(position.tolist())].append(index)
    normal_dots = []
    normal_abs_deltas = []
    choices = []
    missing = 0
    for row in sidecar:
        candidates = buckets.get(tuple(row[:3]), ())
        if not candidates:
            missing += 1
            continue
        dots = [float(np.dot(row[3:6], source[index, 3:6]))
                for index in candidates]
        selected = candidates[int(np.argmax(dots))]
        normal_dots.append(max(dots))
        normal_abs_deltas.append(float(np.max(
            np.abs(row[3:6] - source[selected, 3:6]))))
        choices.append(len(candidates))
    result = {
        "status": "sidecar_gpu_attribute_audit",
        "source": {"path": str(args.source), "sha256": sha256(args.source),
                   "vertices": int(len(source)),
                   "faces": int(len(source_indices) // 3)},
        "sidecar": {"path": str(args.sidecar), "sha256": sha256(args.sidecar),
                    "vertices": int(len(sidecar)),
                    "faces": int(len(sidecar_indices) // 3)},
        "position_match": {"matched_vertex_rows": int(len(normal_dots)),
                           "missing_vertex_rows": int(missing),
                           "duplicate_source_position_max_choices": int(max(choices, default=0))},
        "normal_match": {
            "source_normal_norm_min": float(np.linalg.norm(source[:, 3:6], axis=1).min()),
            "source_normal_norm_max": float(np.linalg.norm(source[:, 3:6], axis=1).max()),
            "sidecar_normal_norm_min": float(np.linalg.norm(sidecar[:, 3:6], axis=1).min()),
            "sidecar_normal_norm_max": float(np.linalg.norm(sidecar[:, 3:6], axis=1).max()),
            "sidecar_nonzero_normal_fraction": float(np.mean(
                np.linalg.norm(sidecar[:, 3:6], axis=1) > 1e-6)),
            "dot_min_best_position_match": float(min(normal_dots, default=0.0)),
            "dot_mean_best_position_match": float(np.mean(normal_dots)) if normal_dots else None,
            "max_abs_component_delta_best_position_match": float(max(normal_abs_deltas, default=0.0)),
        },
        "limitations": [
            "position matching is exact float32 tuple matching and chooses the best normal among duplicates",
            "this diagnoses the GPU harness input; it does not repair the sidecar",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
