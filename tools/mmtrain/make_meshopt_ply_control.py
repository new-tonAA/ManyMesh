#!/usr/bin/env python3
"""Create a same-loader PLY control with the pinned meshoptimizer helper."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from bench_mmgeo_holdout import read_ply


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_ply(path: Path, vertices: np.ndarray, indices: np.ndarray) -> None:
    faces = indices.reshape(-1, 3).astype("<u4", copy=False)
    header = ("ply\nformat binary_little_endian 1.0\n"
              f"element vertex {len(vertices)}\n"
              "property float x\nproperty float y\nproperty float z\n"
              "property float nx\nproperty float ny\nproperty float nz\n"
              f"element face {len(faces)}\n"
              "property list uchar int vertex_indices\nend_header\n").encode("ascii")
    record = np.empty(len(faces), dtype=np.dtype([("count", "u1"),
                                                  ("index", "<u4", (3,))]))
    record["count"] = 3
    record["index"] = faces
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + np.ascontiguousarray(vertices, dtype="<f4").tobytes() +
                     record.tobytes())


def simplify(source: Path, output: Path, ratio: float) -> dict:
    vertices, indices = read_ply(source)
    target = max(1, int(round((len(indices) // 3) * ratio)))
    helper = Path(__file__).with_name("meshopt_simplify.cjs")
    with tempfile.TemporaryDirectory(prefix="mm-meshopt-control-") as folder:
        request = Path(folder) / "request.json"
        response = Path(folder) / "response.json"
        request.write_text(json.dumps({
            "positions": vertices[:, :3].astype(np.float32).tolist(),
            "triangles": indices.reshape(-1, 3).tolist(),
            "targetTriangles": target,
            "targetError": 1e6,
        }), encoding="utf-8")
        result = subprocess.run(["node", str(helper), str(request), str(response)],
                                capture_output=True, text=True, check=False, timeout=300)
        if result.returncode:
            raise RuntimeError(result.stderr[-2000:])
        record = json.loads(response.read_text(encoding="utf-8"))
    reduced = np.asarray(record["indices"], dtype=np.uint32)
    if reduced.size == 0 or reduced.size % 3 or int(reduced.max()) >= len(vertices):
        raise ValueError("meshoptimizer returned invalid indices")
    write_ply(output, vertices, reduced)
    return {
        "source": str(source), "source_sha256": sha(source),
        "output": str(output), "output_sha256": sha(output),
        "ratio": ratio, "requested_triangles": target,
        "output_triangles": int(reduced.size // 3),
        "helper_sha256": sha(helper),
        "simplifier": {key: record[key] for key in
                        ("error", "inputTriangles", "requestedTriangles",
                         "outputTriangles", "flags") if key in record},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--ratio", type=float)
    target.add_argument("--target-faces", type=int)
    args = parser.parse_args()
    if args.ratio is not None and not 0.0 < args.ratio < 1.0:
        parser.error("ratio must be between zero and one")
    vertices, indices = read_ply(args.source)
    target_faces = (max(1, int(round((len(indices) // 3) * args.ratio)))
                    if args.ratio is not None else args.target_faces)
    if not 1 <= target_faces < len(indices) // 3:
        parser.error("target faces must be inside the source triangle count")
    receipt = simplify(args.source, args.output,
                       target_faces / (len(indices) // 3))
    # Keep the actual integer target explicit; ratio conversion can round.
    if receipt["requested_triangles"] != target_faces:
        raise AssertionError("internal target face count mismatch")
    receipt_path = args.output.with_suffix(".receipt.json")
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
