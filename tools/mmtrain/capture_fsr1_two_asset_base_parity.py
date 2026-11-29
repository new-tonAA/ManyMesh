#!/usr/bin/env python3
"""Capture frozen FSR1 base outputs and gate the two-asset optimizer run."""

import hashlib
import json
import shlex
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from fsr1_mobile_torch import fsr1_mobile


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_FEASIBILITY_20261128_PROTOCOL.md"
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_BASE_PARITY.json"
BUILD_PROVENANCE = ROOT / "tools/mmtrain/filament_fsr1_build_provenance_20261128.json"
BENCH_SOURCE = ROOT / "samples/mm_bench.cpp"
CAPTURE_ROOT = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/base_capture_v1"
DISTRO = "ManyMesh-Ubuntu-D"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
EXPECTED_BENCH_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
EXPECTED_BENCH_SOURCE_SHA = "6089a1857b26e58fa331c73fc90166675e6da3fcb70a4964d60b8e572f980362"
VIEW_COUNT = 12
TRAIN_VIEWS = tuple(range(8))
WIDTH, HEIGHT = 640, 360
INPUT_WIDTH, INPUT_HEIGHT = 320, 180
MEAN_RMSE_LIMIT, MAX_RMSE_LIMIT, MEAN_PEARSON_LIMIT = 0.015, 0.030, 0.990


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(path)


def camera_rows(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            rows.append(" ".join(fields[:8]))
    return rows


def read_rgb(path, size):
    with Image.open(path) as image:
        image = image.convert("RGB")
        if image.size != size:
            raise ValueError(f"wrong image size {image.size}, expected {size}: {path}")
        return np.asarray(image, dtype=np.float32) / 255.0


def windows_to_wsl(path):
    relative = Path(path).resolve().relative_to(ROOT).as_posix()
    return "/mnt/e/ManyMesh/" + relative


def pearson_rgb(a, b):
    x, y = a.reshape(-1).astype(np.float64), b.reshape(-1).astype(np.float64)
    x -= x.mean()
    y -= y.mean()
    denom = float(np.linalg.norm(x) * np.linalg.norm(y))
    return float(np.dot(x, y) / denom) if denom else 0.0


def capture(key, mode, mesh, expected_rows, receipt):
    out = CAPTURE_ROOT / key
    local_receipt = out / "capture.json"
    mesh_sha = sha(mesh)
    if local_receipt.is_file():
        saved = json.loads(local_receipt.read_text(encoding="utf-8"))
        if saved.get("mesh_sha256") != mesh_sha or saved.get("mode") != mode:
            raise ValueError(f"resumed capture input changed: {key}")
        if camera_rows(saved["camera_file"]) != expected_rows:
            raise ValueError(f"resumed camera rows changed: {key}")
        for image_path, expected in zip(saved["frames"], saved["frame_sha256"]):
            if sha(image_path) != expected:
                raise ValueError(f"resumed image hash mismatch: {image_path}")
        return saved
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"partial capture lacks a completion receipt: {out}")
    out.mkdir(parents=True, exist_ok=True)
    size = (INPUT_WIDTH, INPUT_HEIGHT) if mode == "input" else (WIDTH, HEIGHT)
    eye = [float(v) for v in expected_rows[0].split()[1:4]]
    target = [float(v) for v in expected_rows[0].split()[4:7]]
    camera_file = out / "cameras.txt"
    args = [
        BENCH, "--headless", "--api=vulkan", "--window-size", f"{size[0]}x{size[1]}",
        "--fixed-timestep", "0.0166667", "--out", windows_to_wsl(out / "frame.png"),
        "--eye", ",".join(f"{x:.9g}" for x in eye), "--target", ",".join(f"{x:.9g}" for x in target),
        "--warmup", "0", "--measure", "1", "--views", str(VIEW_COUNT),
        "--camera-out", windows_to_wsl(camera_file), "--no-shadows", "--msaa", "4",
    ]
    if mode == "input":
        args.append("--postprocess-only")
    elif mode == "fsr":
        args.append("--fsr-upscale")
    elif mode != "reference":
        raise ValueError(f"unknown mode {mode}")
    args.append(windows_to_wsl(mesh))
    linux_command = "cd /root/ManyMesh && exec " + shlex.join(args)
    started = time.perf_counter()
    result = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "/bin/bash", "-lc", linux_command],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", timeout=300)
    (out / "command.log").write_text(linux_command + "\n\n" + (result.stdout or ""), encoding="utf-8", newline="\n")
    if result.returncode:
        raise RuntimeError(f"mm_bench failed for {key}, exit {result.returncode}")
    actual_rows = camera_rows(camera_file)
    if actual_rows != expected_rows:
        raise ValueError(f"captured camera ring differs for {key}")
    frames = [out / f"frame_v{i:02d}.png" for i in range(VIEW_COUNT)]
    for frame in frames:
        if not frame.is_file():
            raise FileNotFoundError(frame)
    saved = {
        "key": key, "mode": mode, "mesh": mesh.relative_to(ROOT).as_posix(),
        "mesh_sha256": mesh_sha, "command_sha256": hashlib.sha256(linux_command.encode()).hexdigest(),
        "return_code": result.returncode, "elapsed_seconds": time.perf_counter() - started,
        "camera_file": str(camera_file), "camera_sha256": sha(camera_file),
        "frame_count": len(frames), "frames": [str(p) for p in frames],
        "frame_sha256": [sha(p) for p in frames],
    }
    write_json(local_receipt, saved)
    receipt["captures"][key] = saved
    receipt["capture_progress"] = {"completed": len(receipt["captures"]), "total": 12}
    write_json(RECEIPT, receipt)
    print(f"capture {len(receipt['captures'])}/12: {key}", flush=True)
    return saved


def main():
    torch.set_num_threads(2)
    if RECEIPT.exists():
        raise FileExistsError(f"refusing to overwrite {RECEIPT}")
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    protocol_sha = sha(PROTOCOL)
    runner_sha = sha(Path(__file__))
    if preflight.get("status") != "geometry_preflight_pass":
        raise ValueError("geometry preflight did not pass")
    if preflight.get("protocol_sha256") != protocol_sha:
        raise ValueError("geometry receipt is not bound to the current protocol")
    if len(preflight.get("arms", [])) != 5 or any(a.get("selected_direction_count") != 32 for a in preflight["arms"]):
        raise ValueError("frozen direction set is incomplete")
    build = json.loads(BUILD_PROVENANCE.read_text(encoding="utf-8"))
    if build.get("current_binary_sha256") != EXPECTED_BENCH_SHA:
        raise ValueError("pinned mm_bench binary provenance changed")
    binary_check = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "sha256sum", BENCH],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        check=True, timeout=30).stdout.split()[0]
    if binary_check != EXPECTED_BENCH_SHA:
        raise ValueError(f"live WSL renderer hash mismatch: {binary_check}")
    if sha(BENCH_SOURCE) != EXPECTED_BENCH_SOURCE_SHA:
        raise ValueError("workspace mm_bench source hash differs from pinned renderer provenance")

    expected_rows = {}
    for asset in ("thingi84736", "crystalline_iceplant"):
        cameras = next(a["camera_file"] for a in preflight["arms"] if a["asset"] == asset)
        rows = camera_rows(ROOT / cameras)
        if len(rows) != VIEW_COUNT or sha(ROOT / cameras) != next(a["camera_sha256"] for a in preflight["arms"] if a["asset"] == asset):
            raise ValueError(f"camera manifest changed for {asset}")
        expected_rows[asset] = rows

    receipt = {
        "schema": 1, "status": "capturing_base_parity", "protocol_sha256": protocol_sha,
        "preflight_receipt_sha256": sha(PREFLIGHT), "runner_sha256": runner_sha,
        "renderer_binary_sha256": binary_check, "renderer_source_sha256": EXPECTED_BENCH_SOURCE_SHA,
        "workspace_revision": build["current_workspace_revision"],
        "wsl_revision": build["wsl_build_checkout_revision"],
        "training_views": list(TRAIN_VIEWS), "nontraining_views_used_for_metrics": [],
        "captures": {}, "capture_progress": {"completed": 0, "total": 12},
        "base_parity": None, "candidate_variants_captured": False,
        "decision": None,
    }
    write_json(RECEIPT, receipt)
    for asset in ("thingi84736", "crystalline_iceplant"):
        arm = next(a for a in preflight["arms"] if a["asset"] == asset)
        ref_key = f"{asset}_source_reference"
        ref_path = ROOT / arm["source_reference"]
        capture(ref_key, "reference", ref_path, expected_rows[asset], receipt)

    for arm in preflight["arms"]:
        mesh = ROOT / arm["mesh"]
        if sha(mesh) != arm["mesh_sha256"]:
            raise ValueError(f"frozen base mesh changed: {arm['key']}")
        capture(f"{arm['key']}_input", "input", mesh, expected_rows[arm["asset"]], receipt)
        capture(f"{arm['key']}_fsr", "fsr", mesh, expected_rows[arm["asset"]], receipt)

    parity = {}
    for arm in preflight["arms"]:
        key = arm["key"]
        rows = []
        for view in TRAIN_VIEWS:
            low = read_rgb(CAPTURE_ROOT / f"{key}_input" / f"frame_v{view:02d}.png", (INPUT_WIDTH, INPUT_HEIGHT))
            actual = read_rgb(CAPTURE_ROOT / f"{key}_fsr" / f"frame_v{view:02d}.png", (WIDTH, HEIGHT))
            tensor = torch.from_numpy(low.copy())
            with torch.no_grad():
                predicted = fsr1_mobile(tensor).numpy().clip(0.0, 1.0)
            rmse = float(np.sqrt(np.mean((predicted - actual) ** 2)))
            rows.append({"view": view, "rgb_rmse": rmse, "pearson_rgb": pearson_rgb(predicted, actual)})
        mean_rmse = float(np.mean([r["rgb_rmse"] for r in rows]))
        max_rmse = float(np.max([r["rgb_rmse"] for r in rows]))
        mean_pearson = float(np.mean([r["pearson_rgb"] for r in rows]))
        parity[key] = {
            "mean_rgb_rmse": mean_rmse, "max_view_rgb_rmse": max_rmse,
            "mean_pearson_rgb": mean_pearson, "views": rows,
            "passes_gate": mean_rmse <= MEAN_RMSE_LIMIT and max_rmse <= MAX_RMSE_LIMIT and mean_pearson >= MEAN_PEARSON_LIMIT,
        }
    all_pass = all(v["passes_gate"] for v in parity.values())
    receipt["status"] = "base_parity_pass" if all_pass else "base_parity_fail"
    receipt["base_parity"] = parity
    receipt["decision"] = "advance_to_direction_capture_and_training_gate" if all_pass else "stop_before_direction_capture"
    write_json(RECEIPT, receipt)
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "arms": {k: {"mean_rmse": v["mean_rgb_rmse"], "max_rmse": v["max_view_rgb_rmse"],
                                   "mean_pearson": v["mean_pearson_rgb"], "pass": v["passes_gate"]}
                               for k, v in parity.items()}}, indent=2))


if __name__ == "__main__":
    main()
