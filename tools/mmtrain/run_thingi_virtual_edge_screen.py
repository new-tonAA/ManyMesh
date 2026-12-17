#!/usr/bin/env python3
"""Run a geometry-only virtual-edge feasibility screen on a frozen Thingi10K cohort."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import subprocess
import time
import urllib.request
from pathlib import Path

import numpy as np

WELD = 1e-9
MAX_FILE_BYTES = 24 * 1024 * 1024
MAX_TOTAL_BYTES = 160 * 1024 * 1024


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_stl(data: bytes) -> list[tuple[tuple[float, float, float], ...]]:
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if 84 + count * 50 == len(data):
            result = []
            offset = 84
            for _ in range(count):
                values = struct.unpack_from("<12fH", data, offset)
                result.append((tuple(values[3:6]), tuple(values[6:9]), tuple(values[9:12])))
                offset += 50
            return result
    text = data.decode("ascii")
    vertices = []
    for line in text.splitlines():
        fields = line.strip().split()
        if fields and fields[0].lower() == "vertex" and len(fields) == 4:
            vertices.append(tuple(float(value) for value in fields[1:]))
    if not vertices or len(vertices) % 3:
        raise ValueError("STL is neither valid binary STL nor a complete ASCII triangle list")
    return [tuple(vertices[i:i + 3]) for i in range(0, len(vertices), 3)]


def weld_key(point: tuple[float, float, float]) -> tuple[int, int, int]:
    return tuple(math.floor(value / WELD + 0.5) for value in point)


def build_mesh(triangles):
    positions = []
    index_by_key = {}
    faces = []
    for triangle in triangles:
        face = []
        for point in triangle:
            key = weld_key(point)
            if key not in index_by_key:
                index_by_key[key] = len(positions)
                positions.append(point)
            face.append(index_by_key[key])
        faces.append(face)
    return np.asarray(positions, dtype=np.float64), np.asarray(faces, dtype=np.int64)


def component_count(faces: np.ndarray) -> int:
    parent = list(range(len(faces)))

    def find(value):
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[b] = a

    face_by_vertex = {}
    for face_id, face in enumerate(faces):
        for vertex in face:
            previous = face_by_vertex.setdefault(int(vertex), face_id)
            union(face_id, previous)
    return len({find(face_id) for face_id in range(len(faces))})


def write_obj(path: Path, triangles) -> None:
    with path.open("w", encoding="ascii", newline="\n") as stream:
        for triangle in triangles:
            for x, y, z in triangle:
                stream.write(f"v {x:.17g} {y:.17g} {z:.17g}\n")
        for face_id in range(len(triangles)):
            first = face_id * 3 + 1
            stream.write(f"f {first} {first + 1} {first + 2}\n")


def boundary_signature(positions: np.ndarray, faces: np.ndarray):
    keys = np.rint(positions / WELD).astype(np.int64)
    unique_keys, ids = np.unique(keys, axis=0, return_inverse=True)
    incidence = {}
    for a, b, c in faces:
        tri = (int(ids[a]), int(ids[b]), int(ids[c]))
        for x, y in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            edge = (min(x, y), max(x, y))
            incidence[edge] = incidence.get(edge, 0) + 1
    signature = set()
    for (a, b), count in incidence.items():
        if count == 1:
            pa = tuple(int(value) for value in unique_keys[a])
            pb = tuple(int(value) for value in unique_keys[b])
            signature.add(tuple(sorted((pa, pb))))
    return signature


def topology_audit(positions: np.ndarray, faces: np.ndarray, source_boundary):
    if positions.ndim != 2 or positions.shape[1] != 3 or not np.isfinite(positions).all():
        return {"eligible": False, "reason": "non-finite or malformed positions"}
    if faces.ndim != 2 or faces.shape[1] != 3 or len(faces) == 0:
        return {"eligible": False, "reason": "malformed or empty triangle list"}
    if faces.min() < 0 or faces.max() >= len(positions):
        return {"eligible": False, "reason": "index out of range"}
    keys = np.rint(positions / WELD).astype(np.int64)
    _, ids = np.unique(keys, axis=0, return_inverse=True)
    scale = max(float(np.linalg.norm(np.ptp(positions, axis=0))) ** 2, 1e-30)
    tri = positions[faces]
    area2 = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    degenerate = int(np.count_nonzero(area2 <= 1e-12 * scale))
    welded = ids[faces]
    repeated = int(np.count_nonzero(
        (welded[:, 0] == welded[:, 1])
        | (welded[:, 1] == welded[:, 2])
        | (welded[:, 2] == welded[:, 0])
    ))
    duplicates = int(len(welded) - len(np.unique(np.sort(welded, axis=1), axis=0)))
    incidence = {}
    for a, b, c in welded:
        for x, y in ((int(a), int(b)), (int(b), int(c)), (int(c), int(a))):
            edge = (min(x, y), max(x, y))
            count, direction = incidence.get(edge, (0, 0))
            incidence[edge] = (count + 1, direction + (1 if x < y else -1))
    nonmanifold = sum(count > 2 for count, _ in incidence.values())
    inconsistent = sum(count == 2 and direction != 0 for count, direction in incidence.values())
    boundary = boundary_signature(positions, faces)
    boundary_preserved = boundary == source_boundary
    eligible = (degenerate == 0 and repeated == 0 and duplicates == 0
                and nonmanifold == 0 and inconsistent == 0 and boundary_preserved)
    return {
        "eligible": bool(eligible),
        "degenerate_faces": degenerate,
        "welded_degenerate_faces": repeated,
        "duplicate_faces": duplicates,
        "nonmanifold_edges": nonmanifold,
        "inconsistently_oriented_edges": inconsistent,
        "boundary_edges": sum(count == 1 for count, _ in incidence.values()),
        "boundary_preserved": bool(boundary_preserved),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection", type=Path)
    parser.add_argument("asset_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--port", type=Path, required=True, help="path to pinned port's simplify.ts")
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()

    cohort = json.loads(args.selection.read_text(encoding="utf-8"))
    args.asset_dir.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    rows = []
    for item in cohort["items"]:
        file_id = item["file_id"]
        mesh_path = args.asset_dir / f"{file_id}.stl"
        if mesh_path.exists():
            data = mesh_path.read_bytes()
        else:
            download_url = item["mirror_url"]
            request = urllib.request.Request(download_url, headers={"User-Agent": "ManyMesh-research/1.0"})
            with urllib.request.urlopen(request, timeout=45) as response:
                data = response.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ValueError(f"{file_id}: file exceeds {MAX_FILE_BYTES} byte cap")
        total_bytes += len(data)
        if total_bytes > MAX_TOTAL_BYTES:
            raise ValueError(f"downloaded cohort exceeds {MAX_TOTAL_BYTES} byte cap")
        mesh_path.write_bytes(data)

        triangles = parse_stl(data)
        positions, faces = build_mesh(triangles)
        input_components = component_count(faces)
        target = len(faces) // 2
        obj_path = args.asset_dir / f"{file_id}.obj"
        receipt_path = args.asset_dir / f"{file_id}.result.json"
        write_obj(obj_path, triangles)
        command = [
            "node", "--import", "tsx", str(Path(__file__).with_name("run_wild_mesh_baseline.ts")),
            str(args.port), str(obj_path), str(target), str(receipt_path),
        ]
        started = time.perf_counter()
        subprocess.run(command, cwd=args.repo, check=True, capture_output=True, text=True)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        result = json.loads(receipt_path.read_text(encoding="utf-8"))
        output_positions = np.asarray(result["outputPositions"], dtype=np.float64)
        output_faces = np.asarray(result["outputFaces"], dtype=np.int64)
        source_boundary = boundary_signature(positions, faces)
        topology = topology_audit(output_positions, output_faces, source_boundary)
        stats = result["stats"]
        virtual_edges = int(stats.get("virtualEdges", 0))
        generated_virtual_edges = int(
            stats.get("virtualEdgeDiagnostics", {}).get("generatedVirtualEdges", 0)
        )
        exact_budget = len(output_faces) == target
        eligible = (
            generated_virtual_edges > 0
            and exact_budget
            and topology.get("eligible", False)
        )
        rows.append({
            "file_id": file_id,
            "thing_id": item["thing_id"],
            "license": item["license"],
            "source_url": item["source_url"],
            "download_url": item["mirror_url"],
            "source_sha256": digest(data),
            "source_bytes": len(data),
            "source_faces": len(faces),
            "metadata_components": item["components_metadata"],
            "measured_components": input_components,
            "target_faces": target,
            "output_faces": len(output_faces),
            "virtual_edges": virtual_edges,
            "generated_virtual_edges": generated_virtual_edges,
            "stopped_reason": stats.get("stoppedReason"),
            "topology": topology,
            "strictly_eligible": eligible,
            "port_elapsed_ms_including_node_startup": elapsed_ms,
        })
        print(json.dumps({"file_id": file_id, "components": input_components, "virtual_edges": virtual_edges,
                          "faces": f"{len(output_faces)}/{target}", "eligible": eligible}), flush=True)

    receipt = {
        "selection": str(args.selection),
        "selection_sha256": digest(args.selection.read_bytes()),
        "port_revision": args.revision,
        "quality_scored": False,
        "asset_count": len(rows),
        "strictly_eligible_count": sum(row["strictly_eligible"] for row in rows),
        "total_source_bytes": total_bytes,
        "items": rows,
    }
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"assets": len(rows), "eligible": receipt["strictly_eligible_count"], "output": str(args.output)}))


if __name__ == "__main__":
    main()
