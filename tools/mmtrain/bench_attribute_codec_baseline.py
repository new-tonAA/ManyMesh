#!/usr/bin/env python3
"""Run the research-only attribute-complete Draco baseline.

The helper encodes position/normal/UV attributes and appends the raw material
and submesh byte count to the payload accounting.  Decoded PLYs are emitted so
the existing Iris Xe harness can score them.  Face-material remapping is not
claimed as production-ready; the emitted diagnostic uses zero IDs.
"""

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
from cluster_quantized_sidecar import read_ply, sha256, write_ply  # noqa: E402


HELPER = Path(__file__).with_name("attribute_codec_baseline.cjs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--bits", type=int, nargs="+", default=[10, 12, 14])
    args = parser.parse_args()
    if any(bits < 8 or bits > 16 for bits in args.bits):
        parser.error("bits must be 8..16")

    vertices, indices, materials, submeshes = read_ply(args.input)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="attribute-codec-") as directory:
        source = Path(directory) / "input.json"
        target = Path(directory) / "output.json"
        source.write_text(json.dumps({
            "bits": args.bits,
            "positions": vertices[:, :3].tolist(),
            "normals": vertices[:, 3:6].tolist(),
            "uvs": vertices[:, 6:8].tolist(),
            "triangles": indices.tolist(),
        }), encoding="utf-8")
        subprocess.run(["node", str(HELPER), str(source), str(target)],
                       cwd=ROOT, check=True, timeout=180)
        payload = json.loads(target.read_text(encoding="utf-8"))

    rows = []
    for row in payload["results"]:
        result = {key: row[key] for key in (
            "codec", "bits", "codecBytes", "faceAttributeBytes", "bytes",
            "encodeMs", "decodeMs", "payloadSha256") if key in row}
        if "error" in row:
            result["error"] = row["error"]
            rows.append(result)
            continue
        decoded_vertices = np.column_stack((
            np.asarray(row["positions"], dtype=np.float32).reshape(-1, 3),
            np.asarray(row["normals"], dtype=np.float32).reshape(-1, 3),
            np.asarray(row["uvs"], dtype=np.float32).reshape(-1, 2)))
        decoded_indices = np.asarray(row["indices"], dtype=np.uint32).reshape(-1, 3)
        decoded_materials = np.zeros(len(decoded_indices), dtype=np.uint32)
        decoded_submeshes = np.zeros(len(decoded_indices), dtype=np.uint32)
        output = args.output_dir / f"draco_attr_q{row['bits']}.ply"
        write_ply(output, decoded_vertices, decoded_indices,
                  decoded_materials, decoded_submeshes)
        result.update({
            "decoded_vertices": int(len(decoded_vertices)),
            "decoded_faces": int(len(decoded_indices)),
            "decoded_ply": str(output),
            "decoded_ply_sha256": sha256(output),
            "decode_p50_ms": float(np.median(row["decodeMs"])),
        })
        rows.append(result)

    receipt = {
        "status": "attribute_complete_draco_baseline",
        "input": {"path": str(args.input), "sha256": sha256(args.input),
                  "vertices": int(len(vertices)), "faces": int(len(indices))},
        "bits": args.bits,
        "face_attribute_bytes": int(len(indices) * 8),
        "rows": rows,
        "limitations": [
            "Draco encodes position/normal/UV; material/submesh bytes are counted raw",
            "decoded diagnostic PLY uses zero material/submesh IDs because face remapping is not reconstructed",
            "research-only baseline; no .mmb or renderer API change",
            "CPU decode is not a phone or complete-frame measurement",
        ],
        "script_sha256": sha256(Path(__file__)),
        "helper_sha256": sha256(HELPER),
    }
    (args.output_dir / "receipt.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
