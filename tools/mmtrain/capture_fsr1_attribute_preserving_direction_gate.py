#!/usr/bin/env python3
"""Capture attribute-preserving signed probes and test FSR1 derivative fidelity."""

import hashlib
import json
import shlex
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from scipy.stats import spearmanr

from fsr1_mobile_torch import fsr1_mobile


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_ATTRIBUTE_PRESERVING_DIRECTION_GATE_PROTOCOL_20261129.md"
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_preflight_20261128_V2.json"
BASE_PARITY = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_base_capture_20261129.json"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_attribute_preserving_direction_gate_20261129.json"
CAPTURE_ROOT = ROOT / "out/fsr1-attribute-preserving-captures-20261129/direction_v1"
BASE_CAPTURE_ROOT = ROOT / "out/fsr1-attribute-preserving-captures-20261129/base_v1"
DISTRO = "ManyMesh-Ubuntu-D"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
BENCH_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
BENCH_SOURCE_SHA = "6089a1857b26e58fa331c73fc90166675e6da3fcb70a4964d60b8e572f980362"
VIEW_COUNT = 12
TRAIN_VIEWS = tuple(range(8))
INPUT_SIZE = (320, 180)
OUTPUT_SIZE = (640, 360)
BOOTSTRAP_SEED = 20261215
BOOTSTRAP_SAMPLES = 2000
RHO_MIN, BOOTSTRAP_MIN, SIGN_MIN = 0.50, 0.0, 0.70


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


def verify_capture_record(folder, expected_mesh_hash=None, expected_mode=None):
    capture_file = folder / "capture.json"
    saved = json.loads(capture_file.read_text(encoding="utf-8"))
    if expected_mesh_hash is not None and saved.get("mesh_sha256") != expected_mesh_hash:
        raise ValueError(f"capture mesh hash mismatch: {folder}")
    if expected_mode is not None and saved.get("mode") != expected_mode:
        raise ValueError(f"capture mode mismatch: {folder}")
    if len(saved.get("frames", [])) != VIEW_COUNT or len(saved.get("frame_sha256", [])) != VIEW_COUNT:
        raise ValueError(f"capture frame count mismatch: {folder}")
    for image, expected in zip(saved["frames"], saved["frame_sha256"]):
        if sha(image) != expected:
            raise ValueError(f"capture frame hash mismatch: {image}")
    if sha(saved["camera_file"]) != saved["camera_sha256"]:
        raise ValueError(f"capture camera hash mismatch: {folder}")
    return saved


def read_rgb(path, size):
    with Image.open(path) as image:
        image = image.convert("RGB")
        if image.size != size:
            raise ValueError(f"image size mismatch {image.size} != {size}: {path}")
        return np.asarray(image, dtype=np.float32) / 255.0


def windows_to_wsl(path):
    return "/mnt/e/ManyMesh/" + Path(path).resolve().relative_to(ROOT).as_posix()


def capture(key, mode, mesh, expected_rows, receipt):
    out = CAPTURE_ROOT / key
    local_receipt = out / "capture.json"
    mesh_hash = sha(mesh)
    if local_receipt.is_file():
        old = json.loads(local_receipt.read_text(encoding="utf-8"))
        if old.get("mesh_sha256") != mesh_hash or old.get("mode") != mode:
            raise ValueError(f"resume input mismatch for {key}")
        if camera_rows(old["camera_file"]) != expected_rows:
            raise ValueError(f"resume camera mismatch for {key}")
        for path, expected in zip(old["frames"], old["frame_sha256"]):
            if sha(path) != expected:
                raise ValueError(f"resume frame hash mismatch: {path}")
        receipt["captures"][key] = old
        receipt["capture_progress"] = {"completed": len(receipt["captures"]), "total": 640}
        write_json(RECEIPT, receipt)
        return old
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"partial capture has no receipt: {out}")
    out.mkdir(parents=True, exist_ok=True)
    size = INPUT_SIZE if mode == "input" else OUTPUT_SIZE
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
    else:
        raise ValueError(mode)
    args.append(windows_to_wsl(mesh))
    linux_command = "cd /root/ManyMesh && exec " + shlex.join(args)
    started = time.perf_counter()
    result = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "/bin/bash", "-lc", linux_command],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace", timeout=300)
    (out / "command.log").write_text(linux_command + "\n\n" + (result.stdout or ""), encoding="utf-8", newline="\n")
    if result.returncode:
        raise RuntimeError(f"mm_bench failed for {key}, exit {result.returncode}")
    if camera_rows(camera_file) != expected_rows:
        raise ValueError(f"camera rows changed for {key}")
    frames = [out / f"frame_v{i:02d}.png" for i in range(VIEW_COUNT)]
    if any(not p.is_file() for p in frames):
        raise FileNotFoundError(f"incomplete frame set for {key}")
    saved = {
        "key": key, "mode": mode, "mesh": mesh.relative_to(ROOT).as_posix(),
        "mesh_sha256": mesh_hash, "command_sha256": hashlib.sha256(linux_command.encode()).hexdigest(),
        "return_code": result.returncode, "elapsed_seconds": time.perf_counter() - started,
        "camera_file": str(camera_file), "camera_sha256": sha(camera_file),
        "frame_count": VIEW_COUNT, "frames": [str(p) for p in frames],
        "frame_sha256": [sha(p) for p in frames],
    }
    write_json(local_receipt, saved)
    receipt["captures"][key] = saved
    receipt["capture_progress"] = {"completed": len(receipt["captures"]), "total": 640}
    write_json(RECEIPT, receipt)
    n = len(receipt["captures"])
    if n % 16 == 0 or n == 640:
        print(f"capture {n}/640: {key}", flush=True)
    return saved


def loss(image, target):
    return float(np.mean((image - target) ** 2))


def derivative_pair(plus_input, minus_input, plus_fsr, minus_fsr, target, epsilon):
    plus_low = read_rgb(plus_input, INPUT_SIZE)
    minus_low = read_rgb(minus_input, INPUT_SIZE)
    midpoint = torch.from_numpy((0.5 * (plus_low + minus_low)).copy()).requires_grad_(True)
    tangent = (plus_low - minus_low) / (2.0 * epsilon)
    target_tensor = torch.from_numpy(target.copy())
    prediction = fsr1_mobile(midpoint)
    objective = torch.mean((prediction - target_tensor) ** 2)
    gradient, = torch.autograd.grad(objective, midpoint)
    predicted = float(np.sum(gradient.detach().numpy() * tangent))
    plus_image = read_rgb(plus_fsr, OUTPUT_SIZE)
    minus_image = read_rgb(minus_fsr, OUTPUT_SIZE)
    actual = (loss(plus_image, target) - loss(minus_image, target)) / (2.0 * epsilon)
    return predicted, actual


def bootstrap_rho_lower(predicted, actual, seed):
    rng = np.random.default_rng(seed)
    predicted, actual = np.asarray(predicted), np.asarray(actual)
    values = np.empty(BOOTSTRAP_SAMPLES, dtype=np.float64)
    for i in range(BOOTSTRAP_SAMPLES):
        idx = rng.integers(0, len(predicted), size=len(predicted))
        value = spearmanr(predicted[idx], actual[idx]).statistic
        values[i] = value if np.isfinite(value) else -1.0
    return float(np.quantile(values, 0.025))


def main():
    torch.set_num_threads(2)
    geometry = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    base = json.loads(BASE_PARITY.read_text(encoding="utf-8"))
    if geometry.get("status") != "attribute_preserving_geometry_pass":
        raise ValueError("attribute-preserving geometry gate did not pass")
    if base.get("status") != "fresh_base_parity_pass":
        raise ValueError("fresh base parity gate did not pass")
    if len(geometry.get("arms", {})) != 5 or any(
            len(arm.get("directions", [])) != 32 or not arm.get("all_pairs_pass")
            for arm in geometry["arms"].values()):
        raise ValueError("five complete 32-pair geometry arms are required")
    protocol_hash = sha(PROTOCOL)
    if base.get("geometry_receipt_sha256") != sha(PREFLIGHT):
        raise ValueError("fresh base capture references a different geometry receipt")
    if base.get("renderer_binary_sha256") != BENCH_SHA:
        raise ValueError("fresh base capture used a different renderer binary")
    live_binary_hash = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "sha256sum", BENCH],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        check=True, timeout=30).stdout.split()[0]
    if live_binary_hash != BENCH_SHA or base.get("renderer_binary_sha256") != BENCH_SHA:
        raise ValueError("live renderer binary differs from pinned build")
    if RECEIPT.exists():
        receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
        if receipt.get("status") in ("derivative_gate_pass", "derivative_gate_fail"):
            raise FileExistsError(f"completed derivative receipt already exists: {RECEIPT}")
        if (receipt.get("protocol_sha256") != protocol_hash or
                receipt.get("geometry_receipt_sha256") != sha(PREFLIGHT) or
                receipt.get("base_parity_receipt_sha256") != sha(BASE_PARITY) or
                receipt.get("runner_sha256") != sha(Path(__file__))):
            raise ValueError("partial derivative receipt does not match current frozen inputs")
    else:
        receipt = None
    arms = []
    for key, source in geometry["arms"].items():
        arm = {"key": key, "asset": source["asset"], "method": source["method"],
               "directions": source["directions"], "variant_hashes": {}}
        for direction in arm["directions"]:
            for sign in ("plus", "minus"):
                variant = direction[sign]
                variant_path, expected_hash = variant["mesh"], variant["mesh_sha256"]
                if sha(ROOT / variant_path) != expected_hash:
                    raise ValueError(f"attribute-preserving signed geometry hash changed: {variant_path}")
                arm["variant_hashes"][variant_path] = expected_hash
        arms.append(arm)
    if receipt is None:
        receipt = {
            "schema": 1, "status": "capturing_directions", "protocol_sha256": protocol_hash,
            "geometry_receipt_sha256": sha(PREFLIGHT), "base_parity_receipt_sha256": sha(BASE_PARITY),
            "runner_sha256": sha(Path(__file__)), "renderer_binary_sha256": BENCH_SHA,
            "renderer_source_sha256": BENCH_SOURCE_SHA,
            "training_views": list(TRAIN_VIEWS), "candidate_metric_views": list(TRAIN_VIEWS),
            "nontraining_views_used_for_statistics": [], "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_samples": BOOTSTRAP_SAMPLES, "captures": {},
            "capture_progress": {"completed": 0, "total": 640},
            "arm_results_partial": {}, "decision": None,
        }
        write_json(RECEIPT, receipt)

    cameras_by_asset = {}
    targets_by_asset = {}
    for asset in ("thingi84736", "crystalline_iceplant"):
        ref_key = f"{asset}_source_reference"
        ref_capture = verify_capture_record(BASE_CAPTURE_ROOT / ref_key, expected_mode="reference")
        receipt_capture = base.get("captures", {}).get(ref_key)
        if receipt_capture is None or receipt_capture.get("frame_sha256") != ref_capture["frame_sha256"]:
            raise ValueError(f"base receipt/source capture mismatch: {ref_key}")
        cameras_by_asset[asset] = camera_rows(ref_capture["camera_file"])
        expected_camera = camera_rows(ROOT / base["assets"][asset]["camera_file"])
        if cameras_by_asset[asset] != expected_camera:
            raise ValueError(f"fresh source camera ring changed: {asset}")
        targets_by_asset[asset] = [
            read_rgb(BASE_CAPTURE_ROOT / ref_key / f"frame_v{view:02d}.png", OUTPUT_SIZE)
            for view in TRAIN_VIEWS
        ]

    for arm in arms:
        key = arm["key"]
        expected_base_hash = geometry["arms"][key]["base_mesh_sha256"]
        for mode in ("input", "fsr"):
            saved = verify_capture_record(BASE_CAPTURE_ROOT / f"{key}_{mode}",
                                          expected_mesh_hash=expected_base_hash,
                                          expected_mode=mode)
            receipt_capture = base.get("captures", {}).get(f"{key}_{mode}")
            if receipt_capture is None or receipt_capture.get("frame_sha256") != saved["frame_sha256"]:
                raise ValueError(f"base receipt/capture mismatch: {key}_{mode}")
            if camera_rows(saved["camera_file"]) != cameras_by_asset[arm["asset"]]:
                raise ValueError(f"fresh base camera ring changed: {key}_{mode}")
        geom_dir = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/directions" / key
        frozen = np.load(geom_dir / "frozen_directions.npz", allow_pickle=False)
        if len(arm["directions"]) != 32:
            raise ValueError(f"wrong direction count in {key}")
        rows = cameras_by_asset[arm["asset"]]
        if len(rows) != VIEW_COUNT:
            raise ValueError(f"wrong camera count for {arm['asset']}")
        for index in range(32):
            direction = arm["directions"][index]
            for sign in ("plus", "minus"):
                mesh = ROOT / direction[sign]["mesh"]
                if sha(mesh) != arm["variant_hashes"][mesh.relative_to(ROOT).as_posix()]:
                    raise ValueError(f"variant hash changed: {mesh}")
                for mode in ("input", "fsr"):
                    capture(f"{key}_d{index:02d}_{sign}_{mode}", mode, mesh, rows, receipt)

    outputs = {}
    for arm in arms:
        key = arm["key"]
        geom_dir = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/directions" / key
        frozen = np.load(geom_dir / "frozen_directions.npz", allow_pickle=False)
        target_views = targets_by_asset[arm["asset"]]
        old_result = receipt.get("arm_results_partial", {}).get(key, {})
        direction_rows = list(old_result.get("directions", []))
        done_indices = {row["direction_index"] for row in direction_rows}
        for index, direction in enumerate(arm["directions"]):
            if index in done_indices:
                continue
            epsilon = float(direction["adjusted_epsilon"])
            per_view = []
            for view, target in zip(TRAIN_VIEWS, target_views):
                plus_base = f"{key}_d{index:02d}_plus"
                minus_base = f"{key}_d{index:02d}_minus"
                pred, actual = derivative_pair(
                    CAPTURE_ROOT / f"{plus_base}_input" / f"frame_v{view:02d}.png",
                    CAPTURE_ROOT / f"{minus_base}_input" / f"frame_v{view:02d}.png",
                    CAPTURE_ROOT / f"{plus_base}_fsr" / f"frame_v{view:02d}.png",
                    CAPTURE_ROOT / f"{minus_base}_fsr" / f"frame_v{view:02d}.png",
                    target, float(epsilon))
                per_view.append({"view": int(view), "predicted": pred, "actual": actual})
            predicted = float(np.mean([r["predicted"] for r in per_view]))
            actual = float(np.mean([r["actual"] for r in per_view]))
            direction_rows.append({
                "direction_index": index,
                "candidate_index": int(frozen["candidate_indices"][index]),
                "epsilon": float(epsilon),
                "minimum_oriented_normal_ratio": min(
                    direction["plus"]["minimum_oriented_normal_ratio"],
                    direction["minus"]["minimum_oriented_normal_ratio"]),
                "training_predicted_derivative": predicted,
                "training_actual_derivative": actual,
                "sign_agreement": bool(np.sign(predicted) == np.sign(actual)),
                "views_0_7": per_view,
            })
            if index % 4 == 3 or index == 31:
                direction_rows.sort(key=lambda row: row["direction_index"])
                receipt["arm_results_partial"][key] = {
                    "completed_directions": index + 1,
                    "directions": direction_rows,
                }
                write_json(RECEIPT, receipt)
                print(f"derivative {key}: {index + 1}/32", flush=True)
        predicted = np.asarray([r["training_predicted_derivative"] for r in direction_rows])
        actual = np.asarray([r["training_actual_derivative"] for r in direction_rows])
        rho_value = float(spearmanr(predicted, actual).statistic)
        sign = float(np.mean(np.sign(predicted) == np.sign(actual)))
        lower = bootstrap_rho_lower(predicted, actual, BOOTSTRAP_SEED)
        passed = bool(np.isfinite(rho_value) and rho_value >= RHO_MIN and lower > BOOTSTRAP_MIN and sign >= SIGN_MIN)
        outputs[key] = {
            "spearman_rho": rho_value, "bootstrap_rho_95_lower": lower,
            "sign_agreement": sign, "direction_count": len(direction_rows),
            "passes_gate": passed, "directions": direction_rows,
        }
        receipt["arm_results_partial"][key] = outputs[key]
        write_json(RECEIPT, receipt)

    all_pass = all(item["passes_gate"] for item in outputs.values())
    receipt["status"] = "derivative_gate_pass" if all_pass else "derivative_gate_fail"
    receipt["arm_results"] = outputs
    receipt.pop("arm_results_partial", None)
    receipt["decision"] = "advance_to_all_arm_training_optimizer_gate" if all_pass else "stop_before_optimizer_update"
    receipt["limitations"] = [
        "two reused development assets; no independent asset confirmation",
        "Vulkan llvmpipe software renderer; no hardware GPU or mobile performance evidence",
        "derivative fidelity does not establish image-quality improvement or novelty",
        "only training views 0 to 7 were read for candidate statistics",
    ]
    write_json(RECEIPT, receipt)
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "arms": {key: {"rho": value["spearman_rho"],
                                    "bootstrap_lower": value["bootstrap_rho_95_lower"],
                                    "sign": value["sign_agreement"], "pass": value["passes_gate"]}
                               for key, value in outputs.items()}}, indent=2))


if __name__ == "__main__":
    main()
