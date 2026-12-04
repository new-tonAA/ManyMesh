#!/usr/bin/env python3
"""Research-only sidecar that packs positions, normals, and UVs per cluster.

This is an extension of the position-only ``cluster_quantized_sidecar.py``
screen.  It keeps the same deterministic face clusters and emits an ordinary
PLY for paired image measurements, but stores all three float attribute groups
as little-endian bit streams in the research sidecar.  It is deliberately not
an MMB decoder or a production renderer format.
"""

import argparse
import json
import struct
import sys
import time
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
from cluster_quantized_sidecar import (  # noqa: E402
    FACE,
    HEADER,
    MAGIC,
    pack_bits,
    quantize,
    read_ply,
    sha256,
    write_ply,
)


PACKED_MAGIC = b"MMCA1\0\0\0"
# counts, then position low/scale (6f), normal low/scale (6f), UV low/scale
# (4f).  Scalar lengths are deterministic from counts and the selected bit
# width, so the research record does not need redundant byte offsets.
CLUSTER = struct.Struct("<II16f")


def packed_bytes(values, bits):
    return pack_bits(values, bits)


def normalize(normals):
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    return normals / np.where(length > 1e-12, length, 1.0)


def encode_decode(vertices, indices, materials, submeshes, bits, cluster_faces):
    output_vertices = []
    output_faces = []
    output_materials = []
    output_submeshes = []
    sidecar = bytearray(HEADER.pack(PACKED_MAGIC, 1, bits, 0, 0))
    clusters = []
    face_count = len(indices)
    for first in range(0, face_count, cluster_faces):
        face_indices = indices[first:first + cluster_faces]
        unique, inverse = np.unique(face_indices.reshape(-1), return_inverse=True)
        unique_vertices = vertices[unique]

        pos_low, pos_scale, pos_encoded, decoded_pos = quantize(
            unique_vertices[:, :3], bits)
        normal_low, normal_scale, normal_encoded, decoded_normals = quantize(
            unique_vertices[:, 3:6], bits)
        uv_low, uv_scale, uv_encoded, decoded_uv = quantize(
            unique_vertices[:, 6:8], bits)
        decoded_vertices = unique_vertices.copy()
        decoded_vertices[:, :3] = decoded_pos
        decoded_vertices[:, 3:6] = normalize(decoded_normals)
        decoded_vertices[:, 6:8] = decoded_uv

        cluster_index = sum(len(chunk) for chunk in output_vertices)
        output_vertices.append(decoded_vertices)
        output_faces.append(inverse.reshape(-1, 3) + cluster_index)
        output_materials.append(materials[first:first + len(face_indices)])
        output_submeshes.append(submeshes[first:first + len(face_indices)])

        position_bytes = packed_bytes(pos_encoded, bits)
        normal_bytes = packed_bytes(normal_encoded, bits)
        uv_bytes = packed_bytes(uv_encoded, bits)
        local_indices = inverse.astype("<u2")
        records = np.empty(len(face_indices), dtype=FACE)
        records["index"] = local_indices.reshape(-1, 3)
        records["material"] = materials[first:first + len(face_indices)]
        records["submesh"] = submeshes[first:first + len(face_indices)]
        sidecar.extend(CLUSTER.pack(
            len(unique), len(face_indices),
            *(list(pos_low) + list(pos_scale) +
              list(normal_low) + list(normal_scale) +
              list(uv_low) + list(uv_scale))))
        sidecar.extend(position_bytes)
        sidecar.extend(normal_bytes)
        sidecar.extend(uv_bytes)
        sidecar.extend(records.tobytes())
        clusters.append({
            "faces": len(face_indices),
            "vertices": len(unique),
            "position_bytes": len(position_bytes),
            "normal_bytes": len(normal_bytes),
            "uv_bytes": len(uv_bytes),
        })

    decoded_vertices = np.concatenate(output_vertices, axis=0)
    decoded_faces = np.concatenate(output_faces, axis=0).astype(np.uint32)
    decoded_materials = np.concatenate(output_materials).astype(np.uint32)
    decoded_submeshes = np.concatenate(output_submeshes).astype(np.uint32)
    struct.pack_into("<I", sidecar, 16, len(clusters))
    struct.pack_into("<I", sidecar, 20, face_count)
    return bytes(sidecar), (decoded_vertices, decoded_faces, decoded_materials,
                            decoded_submeshes), clusters


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--bits", type=int, nargs="+", default=[10, 12, 14])
    parser.add_argument("--cluster-faces", type=int, default=128)
    args = parser.parse_args()
    if any(bits < 8 or bits > 16 for bits in args.bits) or args.cluster_faces < 1:
        parser.error("bits must be 8..16 and cluster-faces must be positive")
    vertices, indices, materials, submeshes = read_ply(args.input)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for bits in args.bits:
        started = time.perf_counter()
        sidecar, decoded, clusters = encode_decode(
            vertices, indices, materials, submeshes, bits, args.cluster_faces)
        decode_ms = (time.perf_counter() - started) * 1000.0
        sidecar_path = args.output_dir / f"cluster_attr_q{bits}.mmca"
        ply_path = args.output_dir / f"cluster_attr_q{bits}.ply"
        sidecar_path.write_bytes(sidecar)
        write_ply(ply_path, *decoded)
        rows.append({
            "bits": bits,
            "cluster_faces": args.cluster_faces,
            "clusters": len(clusters),
            "faces": int(len(indices)),
            "input_vertices": int(len(vertices)),
            "decoded_vertices": int(len(decoded[0])),
            "input_bytes": int(args.input.stat().st_size),
            "sidecar_bytes": len(sidecar),
            "byte_reduction": 1.0 - len(sidecar) / args.input.stat().st_size,
            "decode_ms": decode_ms,
            "sidecar_sha256": sha256(sidecar_path),
            "decoded_ply_sha256": sha256(ply_path),
            "sidecar": str(sidecar_path),
            "decoded_ply": str(ply_path),
            "cluster_payload": clusters,
        })
    receipt = {
        "status": "cluster_attribute_packed_sidecar_screen",
        "input": {"path": str(args.input), "sha256": sha256(args.input),
                  "vertices": int(len(vertices)), "faces": int(len(indices))},
        "cluster_faces": args.cluster_faces,
        "attributes": "bit-packed position/normal/UV; uint32 material/submesh",
        "packing": "little-endian bit streams with no per-value padding",
        "rows": rows,
        "limitations": [
            "research-only sidecar; no .mmb or renderer API change",
            "clusters are deterministic contiguous face batches, not a production meshlet builder",
            "decoded PLY expands all attributes to float32, so GPU bandwidth is not measured",
            "payload and CPU decode are asset-load accounting, not phone or complete-frame evidence",
        ],
    }
    receipt_path = args.output_dir / "receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
