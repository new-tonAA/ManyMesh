#!/usr/bin/env python3
"""Allocate per-cluster attribute precision under a fixed sidecar budget.

This is a research-only rate--distortion preflight.  It keeps the input
triangles and cluster boundaries fixed, then chooses one precision from a small
set for each contiguous cluster.  The objective is a frozen normalized
position/normal/UV quantization error; the emitted PLY is used only for the
existing rendered quality harness.  It is not an MMB decoder or a production
format change.
"""

import argparse
import hashlib
import json
import math
import struct
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cluster_quantized_sidecar import FACE, HEADER, pack_bits, read_ply, write_ply


MAGIC = b"MMCA2\0\0\0"
# vertex count, face count, selected bits, then affine boxes for position,
# normal and UV.  The explicit precision field makes mixed-bit streams
# self-describing while keeping the research format deterministic.
CLUSTER = struct.Struct("<III16f")
SCREEN_EYES = ((1.3, 0.55, 2.8), (-1.3, 0.55, 2.8), (0.0, 1.4, 2.8))
SCREEN_SIZE = 256
FOV_Y_DEGREES = 45.0


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def normalize(values):
    length = np.linalg.norm(values, axis=1, keepdims=True)
    return values / np.where(length > 1e-12, length, 1.0)


def screen_position_error(source, decoded, center):
    """Return mean squared projected position error over three frozen eyes."""
    tan_half = math.tan(math.radians(FOV_Y_DEGREES) * 0.5)
    focal = SCREEN_SIZE / (2.0 * tan_half)
    total = 0.0
    for eye_tuple in SCREEN_EYES:
        eye = np.asarray(eye_tuple, dtype=np.float32)
        forward = center - eye
        forward /= max(float(np.linalg.norm(forward)), 1e-12)
        up_world = np.asarray((0.0, 1.0, 0.0), dtype=np.float32)
        right = np.cross(forward, up_world)
        right /= max(float(np.linalg.norm(right)), 1e-12)
        up = np.cross(right, forward)
        def project(points):
            delta = points - eye
            depth = np.maximum(delta @ forward, 1e-4)
            return np.column_stack(((delta @ right) * focal / depth,
                                    (delta @ up) * focal / depth))
        delta = project(decoded) - project(source)
        total += float(np.mean(delta * delta))
    return total / len(SCREEN_EYES)


def candidate(vertices, indices, materials, submeshes, first, cluster_faces, bits,
              bounds_center):
    face_indices = indices[first:first + cluster_faces]
    unique, inverse = np.unique(face_indices.reshape(-1), return_inverse=True)
    source = vertices[unique]
    arrays = []
    errors = []
    for begin, end, weight in ((0, 3, 8.0), (3, 6, 2.0), (6, 8, 1.0)):
        values = source[:, begin:end]
        low = values.min(axis=0)
        extent = values.max(axis=0) - low
        scale = np.where(extent > 0.0, extent, 1.0).astype(np.float32)
        levels = (1 << bits) - 1
        encoded = np.rint((values - low) / scale * levels).astype(np.uint16)
        decoded = low + encoded.astype(np.float32) / levels * scale
        if begin == 3:
            decoded = normalize(decoded)
        arrays.append((low.astype(np.float32), scale, encoded, decoded))
        normalized = (decoded - values) / scale
        if begin == 0:
            # Screen displacement is the dominant term; use a fixed camera
            # set rather than a result-tuned per-asset view.
            errors.append(screen_position_error(values, decoded, bounds_center))
        elif begin == 3:
            errors.append(weight * float(np.mean(normalized * normalized)))
        else:
            errors.append(weight * float(np.mean(normalized * normalized)))

    position = arrays[0]
    normal = arrays[1]
    uv = arrays[2]
    decoded = source.copy()
    decoded[:, :3] = position[3]
    decoded[:, 3:6] = normal[3]
    decoded[:, 6:8] = uv[3]
    position_bytes = pack_bits(position[2], bits)
    normal_bytes = pack_bits(normal[2], bits)
    uv_bytes = pack_bits(uv[2], bits)
    records = np.empty(len(face_indices), dtype=FACE)
    records["index"] = inverse.astype("<u2").reshape(-1, 3)
    records["material"] = materials[first:first + len(face_indices)]
    records["submesh"] = submeshes[first:first + len(face_indices)]
    payload_bytes = (CLUSTER.size + len(position_bytes) + len(normal_bytes)
                     + len(uv_bytes) + records.nbytes)
    return {
        "bits": bits,
        "first": first,
        "faces": face_indices,
        "unique": unique,
        "inverse": inverse,
        "decoded": decoded,
        "materials": materials[first:first + len(face_indices)],
        "submeshes": submeshes[first:first + len(face_indices)],
        "low": (position[0], normal[0], uv[0]),
        "scale": (position[1], normal[1], uv[1]),
        "encoded": (position[2], normal[2], uv[2]),
        "records": records,
        "bytes": payload_bytes,
        "distortion": sum(errors),
    }


def build_candidates(vertices, indices, materials, submeshes, cluster_faces, choices):
    bounds_center = (vertices[:, :3].min(axis=0) + vertices[:, :3].max(axis=0)) * 0.5
    result = []
    for first in range(0, len(indices), cluster_faces):
        result.append({
            bits: candidate(vertices, indices, materials, submeshes, first,
                            cluster_faces, bits, bounds_center)
            for bits in choices
        })
    return result


def choose(candidates, choices, budget):
    # Keep only the cheapest partial state for each byte count.  Distortion is
    # additive across disjoint clusters; no image metric is treated as additive.
    states = {0: (0.0, [])}
    for cluster in candidates:
        next_states = {}
        for used, (loss, selected) in states.items():
            for bits in choices:
                row = cluster[bits]
                total = used + row["bytes"]
                if total > budget:
                    continue
                previous = next_states.get(total)
                value = (loss + row["distortion"], selected + [bits])
                if previous is None or value[0] < previous[0]:
                    next_states[total] = value
        states = next_states
        if not states:
            raise ValueError("budget cannot encode all clusters")
    used, (loss, selected) = min(states.items(), key=lambda item: (item[1][0], item[0]))
    return used, loss, selected


def encode(candidates, selected_bits, output, vertices, indices, materials, submeshes):
    sidecar = bytearray(HEADER.pack(MAGIC, 1, 0, len(candidates), len(indices)))
    decoded_parts = []
    face_parts = []
    material_parts = []
    submesh_parts = []
    clusters = []
    vertex_offset = 0
    for cluster, bits in zip(candidates, selected_bits):
        row = cluster[bits]
        pos_low, normal_low, uv_low = row["low"]
        pos_scale, normal_scale, uv_scale = row["scale"]
        sidecar.extend(CLUSTER.pack(
            len(row["unique"]), len(row["faces"]), bits,
            *(list(pos_low) + list(pos_scale) + list(normal_low)
              + list(normal_scale) + list(uv_low) + list(uv_scale))))
        for encoded in row["encoded"]:
            sidecar.extend(pack_bits(encoded, bits))
        sidecar.extend(row["records"].tobytes())
        decoded_parts.append(row["decoded"])
        face_parts.append(row["inverse"].reshape(-1, 3) + vertex_offset)
        material_parts.append(row["materials"])
        submesh_parts.append(row["submeshes"])
        clusters.append({"bits": bits, "faces": len(row["faces"]),
                         "vertices": len(row["unique"]), "bytes": row["bytes"],
                         "proxy_distortion": row["distortion"]})
        vertex_offset += len(row["unique"])
    decoded = np.concatenate(decoded_parts, axis=0)
    faces = np.concatenate(face_parts, axis=0).astype(np.uint32)
    mats = np.concatenate(material_parts).astype(np.uint32)
    subs = np.concatenate(submesh_parts).astype(np.uint32)
    output.write_bytes(bytes(sidecar))
    return (decoded, faces, mats, subs), clusters


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--cluster-faces", type=int, default=128)
    parser.add_argument("--bits", type=int, nargs="+", default=[8, 10, 12, 14])
    parser.add_argument("--reference-bits", type=int, default=12)
    args = parser.parse_args()
    choices = tuple(sorted(set(args.bits)))
    if any(bits < 8 or bits > 16 for bits in choices):
        parser.error("bits must be in 8..16")
    if args.reference_bits not in choices or args.cluster_faces < 1:
        parser.error("reference-bits must be one of bits and cluster-faces positive")

    vertices, indices, materials, submeshes = read_ply(args.input)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    candidates = build_candidates(vertices, indices, materials, submeshes,
                                  args.cluster_faces, choices)
    uniform = [args.reference_bits] * len(candidates)
    uniform_rows = [cluster[args.reference_bits] for cluster in candidates]
    uniform_bytes = HEADER.size + sum(row["bytes"] for row in uniform_rows)
    # The fixed file header is common to every allocation; only the cluster
    # payload participates in the byte-budget search.
    used, proxy_loss, selected = choose(candidates, choices,
                                       uniform_bytes - HEADER.size)
    adaptive_path = args.output_dir / "adaptive.mmca2"
    adaptive_decoded, adaptive_clusters = encode(
        candidates, selected, adaptive_path, vertices, indices, materials, submeshes)
    adaptive_ply = args.output_dir / "adaptive.ply"
    write_ply(adaptive_ply, *adaptive_decoded)
    uniform_path = args.output_dir / f"uniform_q{args.reference_bits}.mmca2"
    uniform_decoded, uniform_clusters = encode(
        candidates, uniform, uniform_path, vertices, indices, materials, submeshes)
    uniform_ply = args.output_dir / f"uniform_q{args.reference_bits}.ply"
    write_ply(uniform_ply, *uniform_decoded)
    uniform_loss = sum(row["distortion"] for row in uniform_rows)
    result = {
        "status": "rate_adaptive_attribute_sidecar_preflight",
        "input": {"path": str(args.input), "sha256": sha256(args.input),
                  "vertices": int(len(vertices)), "faces": int(len(indices))},
        "cluster_faces": args.cluster_faces,
        "choices": choices,
        "reference_bits": args.reference_bits,
        "budget_bytes": uniform_bytes,
        "uniform": {"bits": uniform, "bytes": uniform_path.stat().st_size,
                    "proxy_distortion": uniform_loss,
                    "sidecar": str(uniform_path), "ply": str(uniform_ply),
                    "sidecar_sha256": sha256(uniform_path),
                    "ply_sha256": sha256(uniform_ply),
                    "clusters": uniform_clusters},
        "adaptive": {"bits": selected, "bytes": adaptive_path.stat().st_size,
                     "budget_used": used, "proxy_distortion": proxy_loss,
                     "sidecar": str(adaptive_path), "ply": str(adaptive_ply),
                     "sidecar_sha256": sha256(adaptive_path),
                     "ply_sha256": sha256(adaptive_ply),
                     "clusters": adaptive_clusters},
        "allocation": {"adaptive_bits_histogram": {
            str(bits): selected.count(bits) for bits in choices},
            "proxy_definition": "mean projected position MSE over three fixed 256px/45deg eyes + 2*normalized normal MSE + normalized UV MSE",
            "camera": {"eyes": [list(eye) for eye in SCREEN_EYES],
                       "size": [SCREEN_SIZE, SCREEN_SIZE], "fov_y_degrees": FOV_Y_DEGREES},
            "search": "exact byte-budget dynamic program over independent clusters"},
        "elapsed_seconds": time.perf_counter() - started,
        "limitations": [
            "proxy distortion is not PSNR, SSIM, FLIP, silhouette, or human preference",
            "contiguous face batches are not a production meshlet partition",
            "decoded PLY expands attributes to float32, so GPU bandwidth is not measured",
            "no .mmb format or renderer API change; phone and complete-frame costs are unmeasured",
        ],
    }
    receipt = args.output_dir / "receipt.json"
    receipt.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "budget_bytes": uniform_bytes,
                      "uniform_bytes": uniform_path.stat().st_size,
                      "adaptive_bytes": adaptive_path.stat().st_size,
                      "uniform_proxy_distortion": uniform_loss,
                      "adaptive_proxy_distortion": proxy_loss,
                      "adaptive_bits_histogram": result["allocation"]["adaptive_bits_histogram"],
                      "receipt": str(receipt)}, indent=2))


if __name__ == "__main__":
    main()
