#!/usr/bin/env python3
"""Research-only per-cluster position quantization sidecar.

The sidecar is intentionally not an MMB replacement.  It stores independent
triangle clusters with an affine position box, quantized positions, and the
original normal/UV/material/submesh attributes.  Decoding reconstructs an
ordinary renderer PLY so image quality can be measured with the existing
harness.
"""

import argparse
import hashlib
import json
import struct
import time
from pathlib import Path

import numpy as np


MAGIC = b"MMCQ1\0\0\0"
HEADER = struct.Struct("<8sIIII")
CLUSTER = struct.Struct("<II6f")
FACE = np.dtype([("index", "<u2", (3,)), ("material", "<u4"),
                 ("submesh", "<u4")])
PLY_HEADER = """ply
format binary_little_endian 1.0
element vertex {vertices}
property float x
property float y
property float z
property float nx
property float ny
property float nz
property float s
property float t
element face {faces}
property list uchar int vertex_indices
property uint material_id
property uint submesh_id
end_header
"""


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_ply(path):
    raw = path.read_bytes()
    marker = b"end_header"
    end = raw.find(marker)
    if end < 0:
        raise ValueError(f"missing PLY header: {path}")
    cursor = end + len(marker)
    if raw[cursor:cursor + 2] == b"\r\n":
        cursor += 2
    elif raw[cursor:cursor + 1] in (b"\n", b"\r"):
        cursor += 1
    lines = raw[:end].decode("ascii").splitlines()
    vertex_count = int(next(line.split()[2] for line in lines
                             if line.startswith("element vertex ")))
    face_count = int(next(line.split()[2] for line in lines
                           if line.startswith("element face ")))
    vertex_props = sum(line.startswith("property float") for line in lines
                       [next(i for i, line in enumerate(lines)
                             if line.startswith("element vertex ")) + 1:
                        next(i for i, line in enumerate(lines)
                             if line.startswith("element face "))])
    if vertex_props != 8:
        raise ValueError(f"expected 8 float vertex properties, got {vertex_props}")
    vertices = np.frombuffer(raw, dtype="<f4", count=vertex_count * 8,
                             offset=cursor).reshape(vertex_count, 8).copy()
    face_offset = cursor + vertex_count * 8 * 4
    faces = np.frombuffer(raw, dtype=np.dtype([
        ("count", "u1"), ("index", "<u4", (3,)),
        ("material", "<u4"), ("submesh", "<u4")]),
        count=face_count, offset=face_offset).copy()
    if not np.all(faces["count"] == 3):
        raise ValueError("non-triangle face")
    return vertices, faces["index"].astype(np.int64), faces["material"], faces["submesh"]


def write_ply(path, vertices, indices, materials, submeshes):
    records = np.empty(len(indices), dtype=np.dtype([
        ("count", "u1"), ("index", "<u4", (3,)),
        ("material", "<u4"), ("submesh", "<u4")]))
    records["count"] = 3
    records["index"] = indices
    records["material"] = materials
    records["submesh"] = submeshes
    path.write_bytes(PLY_HEADER.format(vertices=len(vertices), faces=len(indices)).encode("ascii")
                     + np.asarray(vertices, dtype="<f4").tobytes()
                     + records.tobytes())


def quantize(values, bits):
    low = values.min(axis=0)
    high = values.max(axis=0)
    extent = high - low
    safe = np.where(extent > 0, extent, 1.0).astype(np.float32)
    levels = (1 << bits) - 1
    q = np.rint((values - low) / safe * levels)
    if bits <= 8:
        encoded = q.astype(np.uint8)
    else:
        encoded = q.astype("<u2")
    decoded = low + encoded.astype(np.float32) / levels * safe
    return low.astype(np.float32), safe, encoded, decoded.astype(np.float32)


def pack_bits(values, bits):
    """Pack unsigned scalar values little-endian, without byte padding per value."""
    packed = bytearray()
    accumulator = 0
    available = 0
    mask = (1 << bits) - 1
    for value in np.asarray(values).reshape(-1):
        accumulator |= (int(value) & mask) << available
        available += bits
        while available >= 8:
            packed.append(accumulator & 0xff)
            accumulator >>= 8
            available -= 8
    if available:
        packed.append(accumulator & 0xff)
    return bytes(packed)


def encode_decode(vertices, indices, materials, submeshes, bits, cluster_faces):
    output_vertices = []
    output_faces = []
    output_materials = []
    output_submeshes = []
    sidecar = bytearray(HEADER.pack(MAGIC, 1, bits, 0, 0))
    clusters = []
    face_count = len(indices)
    for first in range(0, face_count, cluster_faces):
        face_indices = indices[first:first + cluster_faces]
        unique, inverse = np.unique(face_indices.reshape(-1), return_inverse=True)
        unique_vertices = vertices[unique]
        low, scale, encoded, decoded_positions = quantize(unique_vertices[:, :3], bits)
        decoded_vertices = unique_vertices.copy()
        decoded_vertices[:, :3] = decoded_positions
        cluster_index = sum(len(chunk) for chunk in output_vertices)
        output_vertices.append(decoded_vertices)
        output_faces.append(inverse.reshape(-1, 3) + cluster_index)
        output_materials.append(materials[first:first + len(face_indices)])
        output_submeshes.append(submeshes[first:first + len(face_indices)])
        qbytes = pack_bits(encoded, bits)
        local_indices = inverse.astype("<u2")
        records = np.empty(len(face_indices), dtype=FACE)
        records["index"] = local_indices.reshape(-1, 3)
        records["material"] = materials[first:first + len(face_indices)]
        records["submesh"] = submeshes[first:first + len(face_indices)]
        sidecar.extend(CLUSTER.pack(len(unique), len(face_indices),
                                    *(list(low) + list(scale))))
        sidecar.extend(qbytes)
        sidecar.extend(np.asarray(unique_vertices[:, 3:8], dtype="<f4").tobytes())
        sidecar.extend(records.tobytes())
        clusters.append({"faces": len(face_indices), "vertices": len(unique),
                         "position_bytes": len(qbytes)})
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
    parser.add_argument("--bits", type=int, nargs="+", default=[10, 12, 14, 16])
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
        sidecar_path = args.output_dir / f"cluster_q{bits}.mmcq"
        ply_path = args.output_dir / f"cluster_q{bits}.ply"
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
        })
    receipt = {
        "status": "cluster_affine_quantized_sidecar_screen",
        "input": {"path": str(args.input), "sha256": sha256(args.input),
                  "vertices": int(len(vertices)), "faces": int(len(indices))},
        "cluster_faces": args.cluster_faces,
        "attributes": "float32 normals and UVs; uint32 material/submesh",
        "position_packing": "little-endian bit stream with no per-value padding",
        "rows": rows,
        "limitations": [
            "research-only sidecar; no .mmb or renderer API change",
            "clusters are deterministic contiguous face batches, not a production meshlet builder",
            "decoded PLY expands positions to float32, so GPU bandwidth is not measured",
            "payload and CPU decode are asset-load accounting, not phone or complete-frame evidence",
        ],
    }
    receipt_path = args.output_dir / "receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
