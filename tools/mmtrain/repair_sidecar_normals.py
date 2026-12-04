#!/usr/bin/env python3
"""Repair a sidecar's zero normal payload for a diagnostic GPU comparison.

This does not change MMB or runtime code.  It copies the best aligned source
normal for exact position matches and uses area-weighted normals only for
generated positions that have no source vertex.
"""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct

import numpy as np


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_ply(path):
    raw = path.read_bytes()
    marker = raw.find(b"end_header")
    if marker < 0:
        raise ValueError(f"missing PLY header: {path}")
    end = marker + len(b"end_header")
    if raw[end:end + 2] == b"\r\n":
        end += 2
    elif raw[end:end + 1] in (b"\n", b"\r"):
        end += 1
    else:
        raise ValueError(f"missing PLY header line ending: {path}")
    lines = raw[:marker].decode("ascii").splitlines()
    vertex_line = next(line for line in lines if line.startswith("element vertex "))
    face_line = next(line for line in lines if line.startswith("element face "))
    vertices = int(vertex_line.split()[2])
    faces = int(face_line.split()[2])
    vertex_properties = sum(line.startswith("property float")
                            for line in lines[lines.index(vertex_line) + 1:lines.index(face_line)])
    if vertex_properties != 8 or b"format binary_little_endian 1.0" not in raw[:marker]:
        raise ValueError("expected the renderer's eight-float binary PLY schema")
    vertex_bytes = vertices * 8 * 4
    vertex_data = np.frombuffer(raw, dtype="<f4", count=vertices * 8,
                                offset=end).reshape(vertices, 8).copy()
    face_offset = end + vertex_bytes
    records = np.frombuffer(raw, dtype=np.dtype([
        ("count", "u1"), ("index", "<u4", (3,)),
        ("material", "<u4"), ("submesh", "<u4")]),
        count=faces, offset=face_offset).copy()
    if not np.all(records["count"] == 3):
        raise ValueError("non-triangle face")
    return raw[:end], vertex_data, records, raw[face_offset + records.nbytes:]


def write_ply(path, header, vertices, records, trailing):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + np.asarray(vertices, dtype="<f4").tobytes()
                     + records.tobytes() + trailing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--sidecar", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source_header, source, _source_faces, _source_tail = read_ply(args.source)
    side_header, sidecar, faces, tail = read_ply(args.sidecar)
    del source_header
    local = sidecar[:, :3]
    points = local[faces["index"]]
    area = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    area_normals = np.zeros_like(local, dtype=np.float64)
    for corner in range(3):
        np.add.at(area_normals, faces["index"][:, corner], area)
    lengths = np.linalg.norm(area_normals, axis=1)
    area_normals[lengths > 1e-12] /= lengths[lengths > 1e-12, None]
    buckets = defaultdict(list)
    for index, position in enumerate(source[:, :3]):
        buckets[tuple(position.tolist())].append(index)
    repaired = sidecar.copy()
    matched = 0
    generated = 0
    for index, position in enumerate(local):
        candidates = buckets.get(tuple(position.tolist()), ())
        if not candidates:
            repaired[index, 3:6] = area_normals[index]
            generated += 1
            continue
        target = area_normals[index]
        best = max(candidates, key=lambda item: float(np.dot(source[item, 3:6], target)))
        repaired[index, 3:6] = source[best, 3:6]
        matched += 1
    write_ply(args.output, side_header, repaired, faces, tail)
    result = {
        "status": "sidecar_normals_repaired_diagnostic",
        "source": {"path": str(args.source), "sha256": sha256(args.source)},
        "input": {"path": str(args.sidecar), "sha256": sha256(args.sidecar)},
        "output": {"path": str(args.output), "sha256": sha256(args.output)},
        "vertices": int(len(repaired)), "faces": int(len(faces)),
        "source_normal_matches": matched, "generated_area_normals": generated,
        "output_normal_norm_min": float(np.linalg.norm(repaired[:, 3:6], axis=1).min()),
        "output_normal_norm_max": float(np.linalg.norm(repaired[:, 3:6], axis=1).max()),
        "limitations": [
            "diagnostic only; it does not alter MMB or runtime APIs",
            "normal transfer chooses the best source chart at duplicate positions",
            "generated vertices use area-weighted normals, not original per-corner attributes",
        ],
    }
    args.output.with_suffix(args.output.suffix + ".json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
