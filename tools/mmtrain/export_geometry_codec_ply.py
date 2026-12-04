#!/usr/bin/env python3
"""Export one decoded position/index codec row as a diagnostic PLY.

The output intentionally carries no source normals, UVs, or material IDs.  A
separate normal-reconstruction pass can make it renderable by the existing
hardware harness, but the result remains a geometry-only codec diagnostic.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from bench_geometry_codecs import run_codecs
from bench_sparse_sidecar_codecs import read_selected_ply, sha256


def write_ply(path, positions, triangles):
    path.parent.mkdir(parents=True, exist_ok=True)
    header = ("ply\nformat binary_little_endian 1.0\n"
              f"element vertex {len(positions)}\n"
              "property float x\nproperty float y\nproperty float z\n"
              f"element face {len(triangles)}\n"
              "property list uchar int vertex_indices\n"
              "property uint material_id\nproperty uint submesh_id\n"
              "end_header\n").encode("ascii")
    vertices = np.asarray(positions, dtype="<f4").reshape(-1, 3).tobytes()
    records = np.empty(len(triangles), dtype=np.dtype([
        ("count", "u1"), ("index", "<u4", (3,)),
        ("material", "<u4"), ("submesh", "<u4")]))
    records["count"] = 3
    records["index"] = np.asarray(triangles, dtype="<u4")
    records["material"] = 0
    records["submesh"] = 0
    path.write_bytes(header + vertices + records.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True,
                        help="selected-cut PLY used as codec input")
    parser.add_argument("--codec", choices=("draco", "meshopt"), default="draco")
    parser.add_argument("--bits", type=int, default=20)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    positions, triangles, _has_attributes = read_selected_ply(args.input)
    receipt = run_codecs(positions, triangles, args.output.parent)
    rows = [row for row in receipt["results"]
            if row.get("codec") == args.codec and int(row.get("bits", -1)) == args.bits]
    if len(rows) != 1:
        raise ValueError(f"missing unique {args.codec} {args.bits}-bit result")
    row = rows[0]
    if "error" in row:
        raise ValueError(row["error"])
    decoded_positions = np.asarray(row.pop("positions"), dtype=np.float32).reshape(-1, 3)
    decoded_triangles = np.asarray(row.pop("indices"), dtype=np.uint32).reshape(-1, 3)
    write_ply(args.output, decoded_positions, decoded_triangles)
    result = {
        "status": "geometry_codec_decoded_ply_exported",
        "input": {"path": str(args.input), "sha256": sha256(args.input),
                  "vertices": int(len(positions)), "faces": int(len(triangles))},
        "codec": {"name": args.codec, "bits": args.bits, "bytes": int(row["bytes"]),
                  "payload_sha256": row.get("payloadSha256"),
                  "median_decode_ms": float(np.median(row["decodeMs"]))},
        "output": {"path": str(args.output), "sha256": sha256(args.output),
                   "vertices": int(len(decoded_positions)),
                   "faces": int(len(decoded_triangles))},
        "limitations": [
            "decoded output has no source normals, UVs, material IDs, or submesh IDs",
            "normal reconstruction is a diagnostic only",
            "codec decode is outside the GPU timestamp and no phone claim is made",
        ],
    }
    receipt_path = args.output.with_suffix(args.output.suffix + ".json")
    receipt_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
