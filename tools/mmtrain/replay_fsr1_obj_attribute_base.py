#!/usr/bin/env python3
"""Re-render pinned Poly Haven base meshes and compare training-view identity."""

import hashlib
import json
import shlex
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_OBJ_ATTRIBUTE_BASE_REPLAY_PROTOCOL_20261128.md"
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json"
IDENTITY = ROOT / "tools/mmtrain/filament_fsr1_obj_attribute_preservation_identity_20261128.json"
OLD_BASE = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/base_capture_v1"
IDENTITY_CAPTURES = ROOT / "out/fsr1-obj-attribute-audit-20261128-v3/captures"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_obj_attribute_base_replay_20261128.json"
OUT = ROOT / "out/fsr1-obj-attribute-audit-20261128-v5"
DISTRO = "ManyMesh-Ubuntu-D"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
BENCH_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
VIEWS, RENDER_VIEWS, IMAGE_SIZE = tuple(range(8)), 12, (320, 180)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def camera_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            rows.append(" ".join(fields[:8]))
    return rows


def pixels(path):
    with Image.open(path) as image:
        image = image.convert("RGB")
        if image.size != IMAGE_SIZE:
            raise ValueError(f"image size mismatch: {path}: {image.size}")
        return np.asarray(image, dtype=np.uint8)


def wsl_path(path):
    return "/mnt/e/ManyMesh/" + Path(path).resolve().relative_to(ROOT).as_posix()


def main():
    if RECEIPT.exists() or OUT.exists():
        raise FileExistsError("refusing to overwrite replay audit artifacts")
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    identity = json.loads(IDENTITY.read_text(encoding="utf-8"))
    if identity.get("status") != "attribute_identity_fail" or len(identity.get("arms", {})) != 3:
        raise ValueError("expected first identity audit receipt is missing")
    live_hash = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "sha256sum", BENCH],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, timeout=30).stdout.split()[0]
    if live_hash != BENCH_SHA:
        raise ValueError("pinned renderer hash mismatch")
    receipt = {"schema": 1, "status": "base_replay_running",
               "protocol_sha256": sha(PROTOCOL), "runner_sha256": sha(Path(__file__)),
               "identity_receipt_sha256": sha(IDENTITY), "preflight_sha256": sha(PREFLIGHT),
               "renderer_binary_sha256": live_hash, "views_used": list(VIEWS),
               "nontraining_views_used": [], "image_size": list(IMAGE_SIZE), "arms": {}}
    OUT.mkdir(parents=True, exist_ok=False)
    for arm in preflight["arms"]:
        if arm["asset"] != "crystalline_iceplant":
            continue
        key, mesh = arm["key"], ROOT / arm["mesh"]
        old = OLD_BASE / f"{key}_input"
        old_capture = json.loads((old / "capture.json").read_text(encoding="utf-8"))
        expected_camera = camera_rows(old_capture["camera_file"])
        folder = OUT / key
        folder.mkdir()
        camera = folder / "cameras.txt"
        fields = expected_camera[0].split()
        args = [BENCH, "--headless", "--api=vulkan", "--window-size", "320x180",
                "--fixed-timestep", "0.0166667", "--out", wsl_path(folder / "frame.png"),
                "--eye", ",".join(fields[1:4]), "--target", ",".join(fields[4:7]),
                "--warmup", "0", "--measure", "1", "--views", str(RENDER_VIEWS),
                "--camera-out", wsl_path(camera), "--no-shadows", "--msaa", "4",
                "--postprocess-only", wsl_path(mesh)]
        command = "cd /root/ManyMesh && exec " + shlex.join(args)
        start = time.perf_counter()
        run = subprocess.run(
            ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "/bin/bash", "-lc", command],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        (folder / "command.log").write_text(command + "\n\n" + (run.stdout or "") + (run.stderr or ""),
                                             encoding="utf-8", newline="\n")
        if run.returncode:
            raise RuntimeError(f"base replay failed for {key}: {run.returncode}")
        actual_camera = camera_rows(camera)
        if actual_camera != expected_camera:
            raise ValueError(f"camera manifest mismatch for {key}")
        rows = []
        for view in VIEWS:
            replay = folder / f"frame_v{view:02d}.png"
            identity_image = IDENTITY_CAPTURES / key / f"frame_v{view:02d}.png"
            old_image = old / f"frame_v{view:02d}.png"
            a, b, c = pixels(replay), pixels(identity_image), pixels(old_image)
            d_identity = a.astype(np.int16) - b.astype(np.int16)
            d_old = a.astype(np.int16) - c.astype(np.int16)
            rows.append({"view": view,
                         "replay_identity_equal": bool(np.array_equal(a, b)),
                         "replay_identity_rmse": float(np.sqrt(np.mean(d_identity.astype(np.float64) ** 2)) / 255),
                         "replay_old_base_equal": bool(np.array_equal(a, c)),
                         "replay_old_base_rmse": float(np.sqrt(np.mean(d_old.astype(np.float64) ** 2)) / 255),
                         "replay_sha256": sha(replay), "identity_sha256": sha(identity_image),
                         "old_base_sha256": sha(old_image)})
        result = {"mesh": str(mesh), "mesh_sha256": sha(mesh),
                  "command_sha256": hashlib.sha256(command.encode()).hexdigest(),
                  "camera_sha256": sha(camera), "elapsed_seconds": time.perf_counter() - start,
                  "views": rows,
                  "identity_replay_pixel_identical": all(row["replay_identity_equal"] for row in rows),
                  "old_base_replay_pixel_identical": all(row["replay_old_base_equal"] for row in rows)}
        receipt["arms"][key] = result
        tmp = RECEIPT.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8", newline="\n")
        tmp.replace(RECEIPT)
        print(f"{key}: identity replay equal={result['identity_replay_pixel_identical']} "
              f"old base equal={result['old_base_replay_pixel_identical']}", flush=True)
    identity_pass = len(receipt["arms"]) == 3 and all(
        arm["identity_replay_pixel_identical"] for arm in receipt["arms"].values())
    old_pass = len(receipt["arms"]) == 3 and all(
        arm["old_base_replay_pixel_identical"] for arm in receipt["arms"].values())
    receipt["identity_replay_pass"] = identity_pass
    receipt["old_base_replay_pass"] = old_pass
    receipt["status"] = "identity_replay_pass_old_base_mismatch" if identity_pass and not old_pass else (
        "base_replay_pass" if identity_pass and old_pass else "base_replay_fail")
    receipt["decision"] = "refresh_polyhaven_base_and_source_captures_in_one_paired_run" if identity_pass and not old_pass else (
        "proceed_with_verified_base_captures" if identity_pass else "stop_and_audit_renderer_or_serializer")
    tmp = RECEIPT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    tmp.replace(RECEIPT)
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"]}, indent=2))


if __name__ == "__main__":
    main()
