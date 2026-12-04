#!/usr/bin/env python3
"""Audit a position-only sidecar against an attribute-complete re-export.

The exporter is allowed to renumber vertices and triangles.  This audit
therefore compares canonical triangle-position multisets at a declared
rounding tolerance instead of comparing serialized arrays byte-for-byte.
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench_sparse_sidecar_codecs import read_selected_ply  # noqa: E402


TOLERANCE_DECIMALS = 6


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_faces(positions, triangles):
    rounded = np.round(np.asarray(positions, dtype=np.float64), TOLERANCE_DECIMALS)
    return Counter(
        tuple(sorted(tuple(float(value) for value in rounded[index])
                     for index in triangle))
        for triangle in np.asarray(triangles, dtype=np.int64)
    )


def describe(path):
    positions, triangles, has_attributes = read_selected_ply(path)
    return {
        "path": str(path),
        "sha256": sha256(path),
        "bytes": path.stat().st_size,
        "vertices": int(len(positions)),
        "faces": int(len(triangles)),
        "attribute_layout": "position_normal_uv" if has_attributes else "position_only",
        "positions": positions,
        "triangles": triangles,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, required=True)
    parser.add_argument("--complete", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    legacy = describe(args.legacy)
    complete = describe(args.complete)
    legacy_faces = canonical_faces(legacy["positions"], legacy["triangles"])
    complete_faces = canonical_faces(complete["positions"], complete["triangles"])
    missing = sum((legacy_faces - complete_faces).values())
    extra = sum((complete_faces - legacy_faces).values())
    result = {
        "status": "static_sidecar_attribute_upgrade_audit",
        "tolerance": {"position_rounding_decimals": TOLERANCE_DECIMALS},
        "legacy": {key: value for key, value in legacy.items()
                   if key not in ("positions", "triangles")},
        "complete": {key: value for key, value in complete.items()
                     if key not in ("positions", "triangles")},
        "geometry": {
            "face_count_equal": legacy["faces"] == complete["faces"],
            "vertex_count_equal": legacy["vertices"] == complete["vertices"],
            "canonical_face_multiset_equal": legacy_faces == complete_faces,
            "missing_faces_after_rounding": missing,
            "extra_faces_after_rounding": extra,
        },
        "limitations": [
            "canonical position comparison permits vertex and triangle renumbering",
            "the audit does not claim normals or UVs match a position-only legacy file",
            "render quality remains the selected-cut quality; no mobile timing is measured",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
