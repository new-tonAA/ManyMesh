#!/usr/bin/env python3
"""Freeze geometry-only eligibility for a second-asset FSR1 estimator check."""

import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "out/polyhaven-candidate-intake-20261124/crystalline_iceplant/geometry.obj"
GEOMETRY_DIR = ROOT / "out/polyhaven-matched-face-20261124/crystalline_iceplant/exports"
CANDIDATE = GEOMETRY_DIR / "manymesh.obj"
REFERENCE = GEOMETRY_DIR / "reference.obj"
COHORT = ROOT / "tools/mmtrain/polyhaven_quality_cohort_20261124.json"
RESERVED = ROOT / "tools/mmtrain/polyhaven_confirmation_pool_20261125.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_CROSS_ASSET_ADJOINT_20261128_PROTOCOL.md"
OUTPUT = ROOT / "out/fsr1-cross-asset-adjoint-20261128/preflight_v2.json"
CAMERA_REFERENCE = ROOT / "out/filament-fsr1-quality-640x360-20261128/crystalline_iceplant/distance_3.3r/reference_msaa4/cameras.txt"
CAMERA_CANDIDATE = ROOT / "out/filament-fsr1-quality-640x360-20261128/crystalline_iceplant/distance_3.3r/manymesh_fsr1/cameras.txt"
BUILD_PROVENANCE = ROOT / "tools/mmtrain/filament_fsr1_build_provenance_20261128.json"
BENCH_SOURCE = ROOT / "samples/mm_bench.cpp"
EXPECTED_SOURCE_SHA256 = "d22864c599b17ceef8730c603c3f38a3d298c00d926e15a10af9645654c41dec"
EXPECTED_CAMERA_SHA256 = "bd4a77ea2ffe71537b3326a63a6c17fe833c78db4b3e8e5343b9298106b3feea"
EXPECTED_BENCH_BINARY_SHA256 = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
EXPECTED_BENCH_SOURCE_SHA256 = "6089a1857b26e58fa331c73fc90166675e6da3fcb70a4964d60b8e572f980362"
EXPECTED_WSL_REVISION = "21cef5a92739edd6d1d751417a2c20efe4ec2a2d"
EXPECTED_SOURCE_FACES = 13094
EXPECTED_CUT_FACES = 6546
NORMALIZED_FRAME_TOLERANCE = 2e-6


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_obj(path):
    vertices, faces = [], []
    with Path(path).open("r", encoding="utf-8", errors="strict") as stream:
        for line_number, line in enumerate(stream, 1):
            fields = line.split()
            if not fields:
                continue
            if fields[0] == "v":
                point = tuple(float(value) for value in fields[1:4])
                if len(point) != 3 or not all(math.isfinite(value) for value in point):
                    raise ValueError(f"invalid vertex at {path}:{line_number}")
                vertices.append(point)
            elif fields[0] == "f":
                face = []
                for item in fields[1:]:
                    token = item.split("/", 1)[0]
                    index = int(token)
                    face.append(index - 1 if index > 0 else len(vertices) + index)
                if len(face) != 3:
                    raise ValueError(f"non-triangle face at {path}:{line_number}")
                if min(face) < 0 or max(face) >= len(vertices):
                    raise ValueError(f"face index out of range at {path}:{line_number}")
                faces.append(tuple(face))
    if not vertices or not faces:
        raise ValueError(f"empty mesh: {path}")
    if len({tuple(sorted(face)) for face in faces}) != len(faces):
        raise ValueError(f"duplicate triangle in {path}")
    lo = tuple(min(point[axis] for point in vertices) for axis in range(3))
    hi = tuple(max(point[axis] for point in vertices) for axis in range(3))
    center = tuple((lo[axis] + hi[axis]) * 0.5 for axis in range(3))
    radius = math.sqrt(sum(((hi[axis] - lo[axis]) * 0.5) ** 2 for axis in range(3)))
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError(f"invalid mesh radius: {path}")

    edge_counts = {}
    for a, b, c in faces:
        for edge in ((a, b), (b, c), (c, a)):
            key = tuple(sorted(edge))
            edge_counts[key] = edge_counts.get(key, 0) + 1
    nonmanifold = sum(count > 2 for count in edge_counts.values())
    boundary_edges = [edge for edge, count in edge_counts.items() if count == 1]
    boundary_vertices = sorted({vertex for edge in boundary_edges for vertex in edge})
    locked = [False] * len(vertices)
    for vertex in boundary_vertices:
        locked[vertex] = True
    return {
        "vertex_count": len(vertices),
        "face_count": len(faces),
        "vertices": vertices,
        "faces": faces,
        "center": center,
        "radius": radius,
        "boundary_edge_count": len(boundary_edges),
        "boundary_vertex_count": len(boundary_vertices),
        "nonmanifold_edge_count": nonmanifold,
        "locked_mask": locked,
    }


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite {OUTPUT}")
    for path in (SOURCE, CANDIDATE, REFERENCE, COHORT, RESERVED, PROTOCOL,
                 CAMERA_REFERENCE, CAMERA_CANDIDATE, BUILD_PROVENANCE,
                 BENCH_SOURCE):
        if not path.is_file():
            raise FileNotFoundError(path)

    cohort = json.loads(COHORT.read_text(encoding="utf-8"))
    reserved = json.loads(RESERVED.read_text(encoding="utf-8"))
    build = json.loads(BUILD_PROVENANCE.read_text(encoding="utf-8"))
    asset = cohort["assets"]["crystalline_iceplant"]
    if asset["license"] != "CC0 per Poly Haven terms":
        raise ValueError("the frozen cohort no longer marks this asset CC0")
    if asset["source_sha256"] != EXPECTED_SOURCE_SHA256:
        raise ValueError("source hash in cohort differs from the frozen asset")
    if "crystalline_iceplant" in reserved["assets"]:
        raise ValueError("asset appears in the reserved confirmation pool")
    if sha256(SOURCE) != EXPECTED_SOURCE_SHA256:
        raise ValueError("source OBJ hash differs from the frozen asset")
    if sha256(CAMERA_REFERENCE) != EXPECTED_CAMERA_SHA256 or \
            sha256(CAMERA_CANDIDATE) != EXPECTED_CAMERA_SHA256:
        raise ValueError("camera manifest hash differs from the frozen 12-view ring")
    if build.get("current_binary_sha256") != EXPECTED_BENCH_BINARY_SHA256:
        raise ValueError("renderer binary hash differs from the recorded WSL build")
    if build.get("wsl_build_checkout_revision") != EXPECTED_WSL_REVISION:
        raise ValueError("WSL build checkout revision changed")
    if sha256(BENCH_SOURCE) != EXPECTED_BENCH_SOURCE_SHA256:
        raise ValueError("workspace mm_bench source changed")

    def camera_rows(path):
        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            fields = line.split()
            if fields and fields[0].isdigit():
                rows.append(" ".join(fields[:8]))
        return rows

    reference_cameras = camera_rows(CAMERA_REFERENCE)
    candidate_cameras = camera_rows(CAMERA_CANDIDATE)
    if len(reference_cameras) != 12 or reference_cameras != candidate_cameras:
        raise ValueError("reference and candidate camera rows differ")

    source = read_obj(SOURCE)
    reference = read_obj(REFERENCE)
    candidate = read_obj(CANDIDATE)
    if source["face_count"] != EXPECTED_SOURCE_FACES:
        raise ValueError("source face count changed")
    if reference["face_count"] != EXPECTED_SOURCE_FACES:
        raise ValueError("reference export is not the full source face count")
    if candidate["face_count"] != EXPECTED_CUT_FACES:
        raise ValueError("ManyMesh candidate is not the frozen 6,546-face cut")

    frame_delta = {
        "center_linf": max(abs(a - b) for a, b in zip(reference["center"], candidate["center"])),
        "radius_abs": abs(reference["radius"] - candidate["radius"]),
        "radius_relative": abs(reference["radius"] - candidate["radius"]) / reference["radius"],
    }
    if frame_delta["center_linf"] > NORMALIZED_FRAME_TOLERANCE:
        raise ValueError(f"candidate/reference center mismatch: {frame_delta}")
    if frame_delta["radius_relative"] > NORMALIZED_FRAME_TOLERANCE:
        raise ValueError(f"candidate/reference scale mismatch: {frame_delta}")
    if candidate["nonmanifold_edge_count"]:
        raise ValueError("candidate contains nonmanifold edges")
    movable = candidate["vertex_count"] - candidate["boundary_vertex_count"]
    if movable < 32:
        raise ValueError("not enough movable vertices for a 32-direction probe")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    receipt = {
        "schema": 1,
        "status": "geometry_preflight_pass",
        "asset": "crystalline_iceplant",
        "asset_role": "second geometry for FSR optimizer development; reused baseline asset, not independent confirmation",
        "license": asset["license"],
        "not_in_reserved_confirmation_pool": True,
        "source_sha256": sha256(SOURCE),
        "source_path": SOURCE.relative_to(ROOT).as_posix(),
        "reference_sha256": sha256(REFERENCE),
        "candidate_sha256": sha256(CANDIDATE),
        "camera_reference_sha256": sha256(CAMERA_REFERENCE),
        "camera_candidate_sha256": sha256(CAMERA_CANDIDATE),
        "camera_count": len(reference_cameras),
        "renderer_binary_sha256": build["current_binary_sha256"],
        "renderer_source_sha256": sha256(BENCH_SOURCE),
        "wsl_build_checkout_revision": build["wsl_build_checkout_revision"],
        "cohort_manifest_sha256": sha256(COHORT),
        "reserved_pool_manifest_sha256": sha256(RESERVED),
        "protocol_sha256": sha256(PROTOCOL),
        "preflight_script_sha256": sha256(__file__),
        "source": {key: source[key] for key in (
            "vertex_count", "face_count", "center", "radius")},
        "reference": {key: reference[key] for key in (
            "vertex_count", "face_count", "center", "radius")},
        "candidate": {key: candidate[key] for key in (
            "vertex_count", "face_count", "center", "radius",
            "boundary_edge_count", "boundary_vertex_count", "nonmanifold_edge_count")},
        "candidate_movable_vertices_after_boundary_lock": movable,
        "normalized_frame_delta": frame_delta,
        "boundary_policy": "lock vertices incident to any one-face edge of the exported cut; this checks only the fixed-topology single-cut derivative experiment",
        "quality_images_read": False,
        "candidate_directions_generated": False,
        "rendering_started": False,
        "limits": [
            "geometry/data provenance only; no derivative or quality evidence",
            "boundary locking is for the exported single cut, not a shared multi-level DAG guarantee",
            "asset was already used in prior development screens",
        ],
    }
    OUTPUT.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": receipt["status"],
        "asset": receipt["asset"],
        "source_faces": source["face_count"],
        "candidate_faces": candidate["face_count"],
        "boundary_vertices": candidate["boundary_vertex_count"],
        "movable_vertices": movable,
        "frame_delta": frame_delta,
        "quality_images_read": False,
        "receipt": OUTPUT.relative_to(ROOT).as_posix(),
    }, indent=2))


if __name__ == "__main__":
    main()
