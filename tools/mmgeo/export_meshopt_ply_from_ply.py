#!/usr/bin/env python3
"""Export an exact-face meshoptimizer cut from a renderer PLY."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from bench_quality_curve_gpu import load_ply
from obj_to_render_ply import write_ply


ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "tools/mmtrain/meshopt_simplify.cjs"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--target-faces", type=int, required=True)
    args = parser.parse_args()
    vertices, flat_indices = load_ply(args.input)
    triangles = flat_indices.reshape(-1, 3)
    if args.target_faces < 1 or args.target_faces > len(triangles):
        raise ValueError("target face count is outside the input range")
    with tempfile.TemporaryDirectory(prefix="meshopt-ply-") as directory:
        directory = Path(directory)
        source = directory / "input.json"
        result = directory / "result.json"
        source.write_text(json.dumps({
            "positions": vertices[:, :3].astype(np.float32).tolist(),
            "triangles": triangles.astype(np.int64).tolist(),
            "targetTriangles": args.target_faces,
            "targetError": 1e6,
        }), encoding="utf-8")
        subprocess.run(["node", str(HELPER), str(source), str(result)],
                       cwd=ROOT, check=True, timeout=180)
        output = json.loads(result.read_text(encoding="utf-8"))
    indices = np.asarray(output["indices"], dtype=np.int64).reshape(-1, 3)
    used, inverse = np.unique(indices, return_inverse=True)
    compact = np.zeros((len(used), 8), dtype="<f4")
    compact[:, :6] = vertices[used, :6]
    write_ply(args.output, compact, inverse.reshape(-1, 3).astype(np.uint32))
    print(json.dumps({"input_faces": len(triangles), "output_faces": len(indices),
                      "output_vertices": len(compact), "output": str(args.output)}))


if __name__ == "__main__":
    main()
