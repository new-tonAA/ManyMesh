#!/usr/bin/env python3
"""Add an explicit attribute-byte floor to a geometry-only codec receipt.

The existing Draco/meshoptimizer screen encodes positions and indices only.
This audit does not pretend to encode normals, UVs, materials, or submeshes;
it adds their uncompressed byte floor to each codec payload so the result
cannot be mistaken for a complete lit-render asset.  It is accounting only,
not a runtime or quality measurement.
"""

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_schema(path):
    raw = path.read_bytes()
    marker = raw.find(b"end_header")
    if marker < 0:
        raise ValueError(f"missing PLY header: {path}")
    end = marker + len(b"end_header")
    if raw[end:end + 2] == b"\r\n":
        end += 2
    elif raw[end:end + 1] in (b"\n", b"\r"):
        end += 1
    header = raw[:marker].decode("ascii").splitlines()
    vertex_line = next(line for line in header if line.startswith("element vertex "))
    face_line = next(line for line in header if line.startswith("element face "))
    vertices = int(vertex_line.split()[2])
    faces = int(face_line.split()[2])
    vertex_block = header[header.index(vertex_line) + 1:header.index(face_line)]
    face_block = header[header.index(face_line) + 1:]
    properties = [line.split() for line in vertex_block if line.startswith("property ")]
    face_properties = [line.split() for line in face_block if line.startswith("property ")]
    names = [fields[-1] for fields in properties]
    required = {"x", "y", "z", "nx", "ny", "nz", "s", "t"}
    if not required.issubset(names):
        raise ValueError(f"{path} is not attribute-complete: {names}")
    if not any(fields[-1] == "material_id" for fields in face_properties):
        raise ValueError(f"{path} has no material_id")
    if not any(fields[-1] == "submesh_id" for fields in face_properties):
        raise ValueError(f"{path} has no submesh_id")
    return {
        "path": str(path),
        "sha256": sha256(path),
        "vertices": vertices,
        "faces": faces,
        "attribute_bytes": vertices * 5 * 4 + faces * 2 * 4,
        "attribute_floor_definition": "float32 normals+UV plus uint32 material+submesh; no headers",
        "header_bytes": end,
        "file_bytes": len(raw),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--case", action="append", required=True,
                        help="LABEL=attribute-complete PLY path")
    parser.add_argument("--bits", type=int, default=20)
    parser.add_argument("--codec", default="draco")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    codec_rows = {}
    for case in receipt["cases"]:
        label = case["label"]
        for row in case["codecs"]:
            if row.get("codec") == args.codec and int(row["bits"]) == args.bits:
                if not row.get("topology_eligible", False):
                    raise ValueError(f"{label} codec row is not topology eligible")
                codec_rows[label] = row
    cases = {}
    for spec in args.case:
        label, path = spec.split("=", 1)
        if label not in codec_rows:
            raise ValueError(f"receipt has no eligible {args.codec} {args.bits}-bit row for {label}")
        schema = read_schema(Path(path))
        row = codec_rows[label]
        complete_floor = int(row["bytes"]) + schema["attribute_bytes"]
        cases[label] = {
            "schema": schema,
            "geometry_codec": {
                "codec": args.codec,
                "bits": args.bits,
                "bytes": int(row["bytes"]),
                "mean": row.get("quality_vs_exact_cut"),
            },
            "attribute_complete_lower_bound_bytes": complete_floor,
            "raw_attribute_complete_ply_bytes": schema["file_bytes"],
            "lower_bound_vs_raw_ply": 1.0 - complete_floor / schema["file_bytes"],
        }
    result = {
        "status": "geometry_codec_attribute_floor_audit",
        "scope": "uncompressed attribute-byte lower bound; no encoded attribute or runtime claim",
        "codec": {"name": args.codec, "position_bits": args.bits,
                  "receipt": str(args.receipt),
                  "receipt_sha256": sha256(args.receipt)},
        "cases": cases,
        "limitations": [
            "normal, UV, material, and submesh values are counted raw, not encoded",
            "codec quality remains geometry-only and is measured against the exact selected cut",
            "the lower bound excludes codec headers, remapping tables, and GPU decode cost",
            "no production format or mobile performance claim",
        ],
        "script_sha256": sha256(Path(__file__)),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
