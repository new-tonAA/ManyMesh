#!/usr/bin/env python3
"""Split one renderer PLY into draw-call chunks without changing triangles."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from bench_quality_curve_gpu import load_ply  # noqa: E402
from obj_to_render_ply import write_ply  # noqa: E402


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--chunks", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.chunks < 1:
        parser.error("--chunks must be positive")
    vertices, flat_indices = load_ply(args.input)
    faces = flat_indices.reshape(-1, 3)
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    for chunk, face_ids in enumerate(np.array_split(np.arange(len(faces)), args.chunks)):
        if len(face_ids) == 0:
            continue
        selected = faces[face_ids]
        used, inverse = np.unique(selected, return_inverse=True)
        chunk_vertices = np.zeros((len(used), 8), dtype="<f4")
        chunk_vertices[:, :vertices.shape[1]] = vertices[used]
        path = args.out / f"chunk_{chunk:03d}.ply"
        write_ply(path, chunk_vertices,
                  inverse.reshape(-1, 3).astype(np.uint32))
        rows.append({"chunk": chunk, "faces": int(len(selected)),
                     "vertices": int(len(used)), "path": str(path),
                     "sha256": digest(path)})
    manifest = {"status": "draw_chunks_exported", "input": str(args.input),
                "input_sha256": digest(args.input), "input_faces": int(len(faces)),
                "chunks_requested": args.chunks, "chunks": rows}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                             encoding="utf-8")
    print(json.dumps({"status": manifest["status"], "chunks": len(rows),
                      "faces": len(faces), "output": str(args.out)}, indent=2))


if __name__ == "__main__":
    main()
