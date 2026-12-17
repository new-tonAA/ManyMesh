#!/usr/bin/env python3
"""Prepare source, virtual-edge, and stock meshoptimizer PLYs for the frozen screen."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from run_thingi_virtual_edge_screen import (
    boundary_signature,
    build_mesh,
    digest,
    parse_stl,
    topology_audit,
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(positions: np.ndarray) -> tuple[np.ndarray, dict]:
    minimum = positions.min(axis=0)
    maximum = positions.max(axis=0)
    center = (minimum + maximum) * 0.5
    extent = float(np.max(maximum - minimum))
    if not math.isfinite(extent) or extent <= 0:
        raise ValueError("source mesh has zero or non-finite extent")
    scale = 2.0 / extent
    normalized = (positions - center) * scale
    return normalized, {"center": center.tolist(), "scale": scale}


def normals(positions: np.ndarray, faces: np.ndarray) -> np.ndarray:
    result = np.zeros_like(positions, dtype=np.float64)
    triangles = positions[faces]
    face_normals = np.cross(triangles[:, 1] - triangles[:, 0],
                            triangles[:, 2] - triangles[:, 0])
    for corner in range(3):
        np.add.at(result, faces[:, corner], face_normals)
    lengths = np.linalg.norm(result, axis=1)
    valid = lengths > 1e-20
    result[valid] /= lengths[valid, None]
    result[~valid] = (0.0, 1.0, 0.0)
    return result.astype(np.float32)


def write_ply(path: Path, positions: np.ndarray, faces: np.ndarray) -> None:
    position32 = np.asarray(positions, dtype=np.float32)
    face32 = np.asarray(faces, dtype=np.uint32)
    vertex = np.column_stack((position32, normals(position32, face32))).astype("<f4")
    face_records = np.empty(len(face32), dtype=np.dtype([
        ("count", "u1"), ("index", "<u4", (3,)),
    ]))
    face_records["count"] = 3
    face_records["index"] = face32
    header = (
        "ply\nformat binary_little_endian 1.0\n"
        f"element vertex {len(position32)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property float nx\nproperty float ny\nproperty float nz\n"
        f"element face {len(face32)}\n"
        "property list uchar uint vertex_indices\nend_header\n"
    ).encode("ascii")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + vertex.tobytes() + face_records.tobytes())


def fibonacci_eyes(count: int = 12, radius: float = 2.8) -> list[list[float]]:
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    eyes = []
    for index in range(count):
        z = 1.0 - 2.0 * (index + 0.5) / count
        radial = math.sqrt(max(0.0, 1.0 - z * z))
        angle = golden_angle * index
        eyes.append([
            radius * radial * math.cos(angle),
            radius * z,
            radius * radial * math.sin(angle),
        ])
    return eyes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--eligibility", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, required=True)
    args = parser.parse_args()

    selection_bytes = args.selection.read_bytes()
    eligibility_bytes = args.eligibility.read_bytes()
    selection = json.loads(selection_bytes)
    eligibility = json.loads(eligibility_bytes)
    if eligibility["selection_sha256"] != digest(selection_bytes):
        raise ValueError("eligibility receipt does not match the frozen selection")
    if eligibility["port_revision"] != "3b9195cb75cf32014bf7a0ff0b1e42f94ecc5fe9":
        raise ValueError("unexpected virtual-edge port revision")
    metadata_by_id = {str(item["file_id"]): item for item in selection["items"]}
    eligible = [item for item in eligibility["items"] if item["strictly_eligible"]]
    if [int(item["file_id"]) for item in eligible] != [492896, 88566, 102249]:
        raise ValueError("eligible set differs from the frozen protocol")

    output_root = args.output
    output_root.mkdir(parents=True, exist_ok=True)
    helper = args.repo_root / "tools/mmtrain/meshopt_simplify.cjs"
    assets = []
    for row in eligible:
        file_id = str(row["file_id"])
        metadata = metadata_by_id[file_id]
        stl_path = args.assets / f"{file_id}.stl"
        source_bytes = stl_path.read_bytes()
        if digest(source_bytes) != row["source_sha256"]:
            raise ValueError(f"{file_id}: source STL hash mismatch")
        source_positions, source_faces = build_mesh(parse_stl(source_bytes))
        if len(source_faces) != row["source_faces"]:
            raise ValueError(f"{file_id}: source face count mismatch")
        normalized_source, transform = normalize(source_positions)
        source_boundary = boundary_signature(normalized_source, source_faces)

        raw_path = args.assets / f"{file_id}.result.json"
        raw_bytes = raw_path.read_bytes()
        raw = json.loads(raw_bytes)
        obj_path = args.assets / f"{file_id}.obj"
        obj_hash = sha(obj_path)
        if raw["inputSha256"] != obj_hash:
            raise ValueError(f"{file_id}: virtual-edge OBJ input hash mismatch")
        wild_positions = np.asarray(raw["outputPositions"], dtype=np.float64)
        wild_faces = np.asarray(raw["outputFaces"], dtype=np.int64)
        world_center = np.asarray(transform["center"], dtype=np.float64)
        wild_positions = (wild_positions - world_center) * transform["scale"]

        with tempfile.TemporaryDirectory(prefix=f"mm-thingi-{file_id}-") as temp:
            temp_path = Path(temp)
            request_path = temp_path / "meshopt_request.json"
            response_path = temp_path / "meshopt_response.json"
            request_path.write_text(json.dumps({
                "positions": normalized_source.astype(np.float32).tolist(),
                "triangles": source_faces.tolist(),
                "targetTriangles": int(row["target_faces"]),
                "targetError": 1e6,
            }), encoding="utf-8")
            completed = subprocess.run(
                ["node", str(helper), str(request_path), str(response_path)],
                cwd=args.repo_root, capture_output=True, text=True, timeout=300,
                check=False,
            )
            if completed.returncode:
                raise RuntimeError(
                    f"{file_id}: meshoptimizer failed: {completed.stderr[-2000:]}"
                )
            meshopt_raw = json.loads(response_path.read_text(encoding="utf-8"))
        meshopt_faces = np.asarray(meshopt_raw["indices"], dtype=np.int64).reshape(-1, 3)
        meshopt_positions = normalized_source.astype(np.float64)

        meshes = {
            "source": (normalized_source, source_faces),
            "wild_mesh": (wild_positions, wild_faces),
            "meshoptimizer": (meshopt_positions, meshopt_faces),
        }
        outputs = {}
        for label, (positions, faces) in meshes.items():
            audit = topology_audit(positions, faces, source_boundary)
            ply_path = output_root / f"{file_id}-{label}.ply"
            write_ply(ply_path, positions, faces)
            outputs[label] = {
                "ply": str(ply_path),
                "ply_sha256": sha(ply_path),
                "faces": int(len(faces)),
                "vertices": int(len(positions)),
                "topology": audit,
                "strict_pair_eligible": (
                    label == "source"
                    or (len(faces) == int(row["target_faces"]) and audit["eligible"])
                ),
            }

        asset_record = {
            "file_id": int(file_id),
            "thing_id": metadata["thing_id"],
            "license": metadata["license"],
            "source_url": metadata["source_url"],
            "mirror_url": metadata["mirror_url"],
            "source_sha256": digest(source_bytes),
            "virtual_edge_obj_sha256": obj_hash,
            "wild_mesh_receipt_sha256": digest(raw_bytes),
            "generated_virtual_edges": int(row["generated_virtual_edges"]),
            "source_faces": int(len(source_faces)),
            "target_faces": int(row["target_faces"]),
            "normalization": transform,
            "meshoptimizer": {
                **meshopt_raw,
                "strict_pair_eligible": outputs["meshoptimizer"]["strict_pair_eligible"],
            },
            "outputs": outputs,
        }
        assets.append(asset_record)
        print(json.dumps({
            "file_id": int(file_id),
            "target_faces": int(row["target_faces"]),
            "wild_mesh_eligible": outputs["wild_mesh"]["strict_pair_eligible"],
            "meshoptimizer_faces": int(len(meshopt_faces)),
            "meshoptimizer_eligible": outputs["meshoptimizer"]["strict_pair_eligible"],
        }), flush=True)

    manifest = {
        "status": "prepared_before_rendering",
        "selection_sha256": digest(selection_bytes),
        "eligibility_receipt_sha256": digest(eligibility_bytes),
        "meshoptimizer_helper_sha256": sha(helper),
        "eyes": fibonacci_eyes(),
        "assets": assets,
        "quality_scored": False,
    }
    manifest_path = output_root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"manifest": str(manifest_path), "assets": len(assets)}))


if __name__ == "__main__":
    main()
