#!/usr/bin/env python3
"""Hash captured images and independently verify DAG-cut boundary invariants."""

import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_dag_interior_adjoint_20261128_RESULT.json"
OUT = ROOT / "tools/mmtrain/filament_fsr1_dag_interior_adjoint_20261128_IMAGES.json"
DATA = ROOT / "out/fsr1-dag-interior-adjoint-20261128"
RENDER = DATA / "render_v2"
BASE_MESH = DATA / "cut_50_normalized.obj"
LOCKED = np.load(DATA / "locked_vertices.npy", allow_pickle=False).astype(bool)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def local_path(value):
    prefix = "/mnt/e/ManyMesh/"
    if not value.startswith(prefix):
        raise ValueError(f"unexpected capture path: {value}")
    return ROOT / value[len(prefix):]


def pose_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            rows.append(" ".join(fields[:8]))
    return rows


def read_obj(path):
    positions, faces = [], []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0] == "v":
            positions.append([float(x) for x in fields[1:4]])
        elif fields and fields[0] == "f":
            face = [int(value.split("/")[0]) - 1 for value in fields[1:]]
            faces.append(face)
    return np.asarray(positions), faces


def main():
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    expected_poses = pose_rows(RENDER / "source_reference/cameras.txt")
    missing, camera_mismatches, frames, geometry_checks = [], [], [], []
    runs = [receipt["base_capture"][name] for name in
            ("source_reference", "cut_input", "cut_fsr")]
    for direction in receipt["directions"]:
        for sign in ("plus", "minus"):
            for mode in ("input_run", "fsr_run"):
                runs.append(direction["captures"][sign][mode])
    for run in runs:
        args = run["command"]
        camera_path = local_path(args[args.index("--camera-out") + 1])
        if not camera_path.is_file():
            missing.append(str(camera_path))
            continue
        got_hash, poses = digest(camera_path), pose_rows(camera_path)
        if got_hash != run["camera_sha256"] or poses != expected_poses:
            camera_mismatches.append(str(camera_path))
        for view, value in enumerate(run["frames"]):
            path = local_path(value)
            if not path.is_file():
                missing.append(str(path))
                continue
            frames.append({"path": value, "view": view, "sha256": digest(path)})

    base_positions, base_faces = read_obj(BASE_MESH)
    if len(base_positions) != len(LOCKED):
        raise ValueError("locked mask and base cut vertex counts differ")
    for direction in receipt["directions"]:
        for sign in ("plus", "minus"):
            path = RENDER / f"direction_{direction['index']:02d}/{sign}/manymesh.obj"
            if not path.is_file():
                missing.append(str(path))
                continue
            positions, faces = read_obj(path)
            boundary_exact = (positions.shape == base_positions.shape and
                              np.array_equal(positions[LOCKED], base_positions[LOCKED]))
            topology_exact = faces == base_faces
            geometry_checks.append({"direction": direction["index"], "sign": sign,
                                    "path": str(path.relative_to(ROOT)),
                                    "locked_vertices_exact": bool(boundary_exact),
                                    "face_indices_exact": bool(topology_exact),
                                    "sha256": digest(path)})

    expected_frames = 3 * 12 + len(receipt["directions"]) * 2 * 2 * 12
    output = {
        "status": "audit_pass" if (not missing and not camera_mismatches and
                    len(frames) == expected_frames and len(geometry_checks) == 64 and
                    all(row["locked_vertices_exact"] and row["face_indices_exact"]
                        for row in geometry_checks)) else "audit_failed",
        "source_receipt_sha256": digest(RECEIPT),
        "preflight_receipt_sha256": receipt["preflight_receipt_sha256"],
        "expected_camera_pose_sha256": hashlib.sha256(
            ("\n".join(expected_poses) + "\n").encode()).hexdigest(),
        "direction_count": len(receipt["directions"]),
        "expected_frame_count": expected_frames, "verified_frame_count": len(frames),
        "expected_geometry_checks": 64, "verified_geometry_checks": len(geometry_checks),
        "locked_vertex_count": int(LOCKED.sum()),
        "missing": missing, "camera_mismatches": camera_mismatches,
        "geometry_checks": geometry_checks, "frames": frames,
    }
    OUT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps({k: output[k] for k in
                      ("status", "expected_frame_count", "verified_frame_count",
                       "expected_geometry_checks", "verified_geometry_checks",
                       "locked_vertex_count", "missing", "camera_mismatches")}, indent=2))


if __name__ == "__main__":
    main()
