#!/usr/bin/env python3
"""Hash and camera audit for the completed local FSR derivative screen."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected.json"
OUT = ROOT / "tools/mmtrain/filament_fsr1_geometry_direction_gradient_20261128_v2_corrected_IMAGES.json"
BASE_CAMERAS = ROOT / "out/filament-fsr1-quality-640x360-replay-20261128/crystalline_iceplant/distance_3.3r/manymesh_fsr1/cameras.txt"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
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


def main():
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    expected_poses = pose_rows(BASE_CAMERAS)
    frames = []
    missing = []
    camera_mismatches = []
    for direction in receipt["directions"]:
        for sign in ("plus", "minus"):
            for mode in ("input_run", "fsr_run"):
                run = direction["captures"][sign][mode]
                camera_path = local_path(run["command"][run["command"].index("--camera-out") + 1])
                if not camera_path.is_file():
                    missing.append(str(camera_path))
                    continue
                got_hash = digest(camera_path)
                got_poses = pose_rows(camera_path)
                if got_hash != run["camera_sha256"] or got_poses != expected_poses:
                    camera_mismatches.append(str(camera_path))
                for view, value in enumerate(run["frames"]):
                    path = local_path(value)
                    if not path.is_file():
                        missing.append(str(path))
                        continue
                    frames.append({"direction": direction["index"], "sign": sign,
                                   "mode": mode, "view": view, "path": value,
                                   "sha256": digest(path)})
    expected_count = len(receipt["directions"]) * 2 * 2 * 12
    output = {
        "status": "audit_pass" if not missing and not camera_mismatches and
                  len(frames) == expected_count else "audit_failed",
        "source_receipt_sha256": digest(RECEIPT),
        "expected_camera_pose_sha256": hashlib.sha256(
            ("\n".join(expected_poses) + "\n").encode()).hexdigest(),
        "direction_count": len(receipt["directions"]),
        "expected_frame_count": expected_count, "verified_frame_count": len(frames),
        "missing": missing, "camera_mismatches": camera_mismatches,
        "frames": frames,
    }
    OUT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps({k: output[k] for k in
                      ("status", "expected_frame_count", "verified_frame_count",
                       "missing", "camera_mismatches")}, indent=2))


if __name__ == "__main__":
    main()
