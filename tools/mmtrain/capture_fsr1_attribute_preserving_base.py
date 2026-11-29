#!/usr/bin/env python3
"""Capture fresh paired FSR1 references and base outputs after OBJ repair."""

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
OLD_PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json"
GEOMETRY = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_preflight_20261128_V2.json"
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_BASE_CAPTURE_PROTOCOL_20261129.md"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_base_capture_20261129.json"
OUT = ROOT / "out/fsr1-attribute-preserving-captures-20261129/base_v1"
DISTRO = "ManyMesh-Ubuntu-D"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
BENCH_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
VIEW_COUNT = 12
TRAIN_VIEWS = tuple(range(8))
OUTPUT_SIZE = (640, 360)
INPUT_SIZE = (320, 180)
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
            raise ValueError(f"image size mismatch {image.size} != {size}: {path}")
        return np.asarray(image, dtype=np.float32) / 255.0


def pearson_rgb(a, b):
    x, y = a.reshape(-1).astype(np.float64), b.reshape(-1).astype(np.float64)
    x -= x.mean()
    y -= y.mean()
    denom = float(np.linalg.norm(x) * np.linalg.norm(y))
    return float(np.dot(x, y) / denom) if denom else 0.0


def wsl_path(path):
    return "/mnt/e/ManyMesh/" + Path(path).resolve().relative_to(ROOT).as_posix()


def capture(key, mode, mesh, expected_rows, receipt):
    folder = OUT / key
    folder.mkdir(parents=True, exist_ok=False)
    size = INPUT_SIZE if mode == "input" else OUTPUT_SIZE
    fields = expected_rows[0].split()
    eye, target = fields[1:4], fields[4:7]
    camera = folder / "cameras.txt"
    args = [BENCH, "--headless", "--api=vulkan", "--window-size", f"{size[0]}x{size[1]}",
            "--fixed-timestep", "0.0166667", "--out", wsl_path(folder / "frame.png"),
            "--eye", ",".join(eye), "--target", ",".join(target), "--warmup", "0",
            "--measure", "1", "--views", str(VIEW_COUNT), "--camera-out", wsl_path(camera),
            "--no-shadows", "--msaa", "4"]
    if mode == "input":
        args.append("--postprocess-only")
    elif mode == "fsr":
        args.append("--fsr-upscale")
    elif mode != "reference":
        raise ValueError(f"unknown capture mode: {mode}")
    args.append(wsl_path(mesh))
    command = "cd /root/ManyMesh && exec " + shlex.join(args)
    started = time.perf_counter()
    run = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "/bin/bash", "-lc", command],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", timeout=300)
    (folder / "command.log").write_text(command + "\n\n" + (run.stdout or ""), encoding="utf-8", newline="\n")
    if run.returncode:
        raise RuntimeError(f"mm_bench failed for {key}, exit {run.returncode}: {run.stdout}")
    if camera_rows(camera) != expected_rows:
        raise ValueError(f"camera manifest mismatch for {key}")
    frames = [folder / f"frame_v{i:02d}.png" for i in range(VIEW_COUNT)]
    if any(not frame.is_file() for frame in frames):
        raise FileNotFoundError(f"incomplete frame set for {key}")
    saved = {"key": key, "mode": mode, "mesh": mesh.relative_to(ROOT).as_posix(),
             "mesh_sha256": sha(mesh), "command_sha256": hashlib.sha256(command.encode()).hexdigest(),
             "return_code": run.returncode, "elapsed_seconds": time.perf_counter() - started,
             "camera_file": str(camera), "camera_sha256": sha(camera),
             "frame_count": VIEW_COUNT, "frames": [str(p) for p in frames],
             "frame_sha256": [sha(p) for p in frames]}
    write_json(folder / "capture.json", saved)
    receipt["captures"][key] = saved
    receipt["capture_progress"] = {"completed": len(receipt["captures"]), "total": 12}
    write_json(RECEIPT, receipt)
    print(f"capture {len(receipt['captures'])}/12: {key}", flush=True)
    return saved


def main():
    torch.set_num_threads(2)
    for path in (RECEIPT, OUT):
        if path.exists():
            raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    old = json.loads(OLD_PREFLIGHT.read_text(encoding="utf-8"))
    geometry = json.loads(GEOMETRY.read_text(encoding="utf-8"))
    if geometry.get("status") != "attribute_preserving_geometry_pass":
        raise ValueError("attribute-preserving geometry gate did not pass")
    if len(geometry.get("arms", {})) != 5 or any(not arm.get("all_pairs_pass") or len(arm.get("directions", [])) != 32
                                                   for arm in geometry["arms"].values()):
        raise ValueError("five complete geometry arms are required")
    live = subprocess.run(["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "sha256sum", BENCH],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          check=True, timeout=30).stdout.split()[0]
    if live != BENCH_SHA:
        raise ValueError(f"pinned renderer hash mismatch: {live}")

    arms = {arm["key"]: arm for arm in old["arms"]}
    for key, arm in geometry["arms"].items():
        source = ROOT / arms[key]["source_reference"]
        mesh = ROOT / arms[key]["mesh"]
        if sha(source) != arms[key]["source_reference_sha256"]:
            raise ValueError(f"source reference hash changed: {key}")
        if sha(mesh) != arm["base_mesh_sha256"]:
            raise ValueError(f"base mesh hash changed: {key}")
    assets = {}
    for arm in old["arms"]:
        asset = arm["asset"]
        row = assets.setdefault(asset, {"camera_file": arm["camera_file"], "camera_sha256": arm["camera_sha256"],
                                        "source_reference": arm["source_reference"],
                                        "source_reference_sha256": arm["source_reference_sha256"]})
        if row["camera_file"] != arm["camera_file"] or row["camera_sha256"] != arm["camera_sha256"]:
            raise ValueError(f"camera file differs between arms for {asset}")
    expected = {}
    for asset, row in assets.items():
        camera = ROOT / row["camera_file"]
        if sha(camera) != row["camera_sha256"]:
            raise ValueError(f"camera file hash changed: {asset}")
        expected[asset] = camera_rows(camera)
        if len(expected[asset]) != VIEW_COUNT:
            raise ValueError(f"expected {VIEW_COUNT} camera rows for {asset}")

    OUT.mkdir(parents=True, exist_ok=False)
    receipt = {"schema": 1, "status": "capturing_fresh_paired_bases",
               "protocol_sha256": sha(PROTOCOL), "runner_sha256": sha(Path(__file__)),
               "legacy_preflight_sha256": sha(OLD_PREFLIGHT), "geometry_receipt_sha256": sha(GEOMETRY),
               "renderer_binary_sha256": live, "training_views": list(TRAIN_VIEWS),
               "nontraining_views_opened": [], "assets": {}, "captures": {},
               "capture_progress": {"completed": 0, "total": 12}, "base_parity": None, "decision": None}
    for asset, row in assets.items():
        receipt["assets"][asset] = {**row, "camera_file_sha256_verified": True}
        capture(f"{asset}_source_reference", "reference", ROOT / row["source_reference"], expected[asset], receipt)
    for arm in old["arms"]:
        key = arm["key"]
        mesh = ROOT / arm["mesh"]
        capture(f"{key}_input", "input", mesh, expected[arm["asset"]], receipt)
        capture(f"{key}_fsr", "fsr", mesh, expected[arm["asset"]], receipt)

    parity = {}
    for arm in old["arms"]:
        key = arm["key"]
        rows = []
        for view in TRAIN_VIEWS:
            low = read_rgb(OUT / f"{key}_input" / f"frame_v{view:02d}.png", INPUT_SIZE)
            actual = read_rgb(OUT / f"{key}_fsr" / f"frame_v{view:02d}.png", OUTPUT_SIZE)
            with torch.no_grad():
                predicted = fsr1_mobile(torch.from_numpy(low.copy())).numpy().clip(0.0, 1.0)
            rmse = float(np.sqrt(np.mean((predicted - actual) ** 2)))
            rows.append({"view": view, "rgb_rmse": rmse, "pearson_rgb": pearson_rgb(predicted, actual)})
        mean_rmse = float(np.mean([r["rgb_rmse"] for r in rows]))
        max_rmse = float(np.max([r["rgb_rmse"] for r in rows]))
        mean_pearson = float(np.mean([r["pearson_rgb"] for r in rows]))
        parity[key] = {"mean_rgb_rmse": mean_rmse, "max_view_rgb_rmse": max_rmse,
                       "mean_pearson_rgb": mean_pearson, "views": rows,
                       "passes_gate": mean_rmse <= MEAN_RMSE_LIMIT and max_rmse <= MAX_RMSE_LIMIT
                       and mean_pearson >= MEAN_PEARSON_LIMIT}
    passed = all(row["passes_gate"] for row in parity.values()) and len(parity) == 5
    receipt["base_parity"] = parity
    receipt["status"] = "fresh_base_parity_pass" if passed else "fresh_base_parity_fail"
    receipt["decision"] = "advance_to_attribute_preserving_direction_capture" if passed else "stop_before_candidate_capture"
    write_json(RECEIPT, receipt)
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "parity": {k: {"mean_rmse": v["mean_rgb_rmse"], "max_rmse": v["max_view_rgb_rmse"],
                                     "mean_pearson": v["mean_pearson_rgb"], "pass": v["passes_gate"]}
                                 for k, v in parity.items()}}, indent=2))


if __name__ == "__main__":
    main()
