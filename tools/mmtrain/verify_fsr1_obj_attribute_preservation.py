#!/usr/bin/env python3
"""Verify zero-displacement OBJ rewrites preserve Poly Haven renderer inputs."""

import hashlib
import json
import shlex
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

from obj_position_preserving_attributes import _parse_geometry, serialize_obj_positions

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "tools/mmtrain/FILAMENT_FSR1_OBJ_ATTRIBUTE_PRESERVATION_IDENTITY_PROTOCOL_20261128.md"
PREFLIGHT = ROOT / "tools/mmtrain/filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json"
BASE_ROOT = ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/base_capture_v1"
RECEIPT = ROOT / "tools/mmtrain/filament_fsr1_obj_attribute_preservation_identity_20261128.json"
OUT = ROOT / "out/fsr1-obj-attribute-audit-20261128-v3"
DISTRO = "ManyMesh-Ubuntu-D"
BENCH = "/root/ManyMesh-build/samples/mm_bench"
BENCH_SHA = "955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31"
VIEWS = tuple(range(8))
RENDER_VIEW_COUNT = 12
IMAGE_SIZE = (320, 180)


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


def read_rgb_u8(path):
    with Image.open(path) as image:
        image = image.convert("RGB")
        if image.size != IMAGE_SIZE:
            raise ValueError(f"image size mismatch: {image.size} != {IMAGE_SIZE}: {path}")
        return np.asarray(image, dtype=np.uint8)


def windows_to_wsl(path):
    return "/mnt/e/ManyMesh/" + Path(path).resolve().relative_to(ROOT).as_posix()


def normal_records(path):
    return np.asarray([[float(value) for value in line.split()[1:4]]
                       for line in Path(path).read_text(encoding="utf-8").splitlines()
                       if line.startswith("vn ")], dtype=np.float64)


def main():
    if RECEIPT.exists() or OUT.exists():
        raise FileExistsError("refusing to overwrite identity audit artifacts")
    protocol_hash = sha(PROTOCOL)
    preflight = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    if preflight.get("status") != "geometry_preflight_pass":
        raise ValueError("geometry preflight did not pass")
    if preflight.get("protocol_sha256") != sha(ROOT / "tools/mmtrain/FILAMENT_FSR1_TWO_ASSET_OPTIMIZER_FEASIBILITY_20261128_PROTOCOL.md"):
        raise ValueError("geometry preflight no longer matches its frozen protocol")
    live_hash = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "sha256sum", BENCH],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, timeout=30).stdout.split()[0]
    if live_hash != BENCH_SHA:
        raise ValueError("live renderer differs from pinned binary")
    receipt = {"schema": 1, "status": "identity_capture_running",
               "protocol_sha256": protocol_hash, "runner_sha256": sha(Path(__file__)),
               "serializer_sha256": sha(ROOT / "tools/mmtrain/obj_position_preserving_attributes.py"),
               "preflight_sha256": sha(PREFLIGHT), "renderer_binary_sha256": live_hash,
               "views_used": list(VIEWS), "nontraining_views_used": [], "image_size": list(IMAGE_SIZE),
               "arms": {}, "decision": None}
    OUT.mkdir(parents=True, exist_ok=False)
    for arm in preflight["arms"]:
        if arm["asset"] != "crystalline_iceplant":
            continue
        key = arm["key"]
        template = ROOT / arm["mesh"]
        frozen = np.load(ROOT / "out/fsr1-two-asset-optimizer-feasibility-20261128-v2/directions" /
                         key / "frozen_directions.npz", allow_pickle=False)
        _, template_positions, template_faces, _, _ = _parse_geometry(template)
        positions = template_positions
        faces = frozen["faces"].astype(np.int64)
        locked = frozen["locked_mask"].astype(bool)
        if not np.array_equal(template_faces, faces):
            raise ValueError(f"template face order differs from frozen geometry for {key}")
        frozen_position_delta = float(np.max(np.abs(frozen["base_positions"] - positions)))
        if frozen_position_delta > 1e-9:
            raise ValueError(f"frozen base positions differ from original OBJ: {frozen_position_delta}")
        mesh = OUT / "identity_meshes" / key / "identity.obj"
        attrs = serialize_obj_positions(template, mesh, positions, faces)
        lines, parsed_positions, parsed_faces, _, _ = _parse_geometry(mesh)
        if not np.array_equal(parsed_positions, positions) or not np.array_equal(parsed_faces, faces):
            raise ValueError(f"identity serialization changed positions/faces for {key}")
        if not np.array_equal(parsed_positions[locked], positions[locked]):
            raise ValueError(f"locked coordinates changed for {key}")
        original_normals, serialized_normals = normal_records(template), normal_records(mesh)
        if original_normals.shape != serialized_normals.shape:
            raise ValueError(f"normal record count changed for {key}")
        normal_delta = float(np.max(np.abs(original_normals - serialized_normals)))
        if normal_delta > 1e-7:
            raise ValueError(f"identity normal rewrite differs by {normal_delta}: {key}")

        base = BASE_ROOT / f"{key}_input"
        base_capture = json.loads((base / "capture.json").read_text(encoding="utf-8"))
        expected_rows = camera_rows(base_capture["camera_file"])
        folder = OUT / "captures" / key
        folder.mkdir(parents=True, exist_ok=False)
        camera_file = folder / "cameras.txt"
        fields = expected_rows[0].split()
        eye = [float(value) for value in fields[1:4]]
        target = [float(value) for value in fields[4:7]]
        args = [BENCH, "--headless", "--api=vulkan", "--window-size", "320x180",
                "--fixed-timestep", "0.0166667", "--out", windows_to_wsl(folder / "frame.png"),
                "--eye", ",".join(f"{value:.9g}" for value in eye),
                "--target", ",".join(f"{value:.9g}" for value in target),
                "--warmup", "0", "--measure", "1", "--views", str(RENDER_VIEW_COUNT),
                "--camera-out", windows_to_wsl(camera_file), "--no-shadows", "--msaa", "4",
                "--postprocess-only", windows_to_wsl(mesh)]
        command = "cd /root/ManyMesh && exec " + shlex.join(args)
        start = time.perf_counter()
        run = subprocess.run(
            ["wsl.exe", "-d", DISTRO, "-u", "root", "--exec", "/bin/bash", "-lc", command],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        (folder / "command.log").write_text(command + "\n\n" + (run.stdout or "") + (run.stderr or ""),
                                             encoding="utf-8", newline="\n")
        if run.returncode:
            raise RuntimeError(f"renderer failed for {key}: {run.returncode}")
        actual_rows = camera_rows(camera_file)
        if actual_rows != expected_rows:
            raise ValueError(f"training camera manifest changed for {key}")
        diffs, image_hashes = [], []
        for view in VIEWS:
            candidate = folder / f"frame_v{view:02d}.png"
            baseline = base / f"frame_v{view:02d}.png"
            a, b = read_rgb_u8(candidate), read_rgb_u8(baseline)
            delta = a.astype(np.int16) - b.astype(np.int16)
            diffs.append({"view": view, "pixel_identical": bool(np.array_equal(a, b)),
                          "rgb_rmse": float(np.sqrt(np.mean(delta.astype(np.float64) ** 2)) / 255.0),
                          "max_abs_channel_delta": int(np.max(np.abs(delta)))})
            image_hashes.append({"candidate_sha256": sha(candidate), "baseline_sha256": sha(baseline)})
        result = {"mesh": str(mesh), "mesh_sha256": sha(mesh), "template_sha256": sha(template),
                  "material_sha256": sha(mesh.parent / "neutral.mtl"), "attributes": attrs,
                  "max_identity_normal_abs_delta": normal_delta,
                  "max_frozen_base_position_abs_delta": frozen_position_delta,
                  "camera_sha256": sha(camera_file),
                  "capture_elapsed_seconds": time.perf_counter() - start,
                  "views": diffs, "image_hashes": image_hashes,
                  "all_views_pixel_identical": all(row["pixel_identical"] for row in diffs)}
        receipt["arms"][key] = result
        write_path = RECEIPT.with_suffix(".json.tmp")
        write_path.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                              encoding="utf-8", newline="\n")
        write_path.replace(RECEIPT)
        print(f"identity {key}: pixel_identical={result['all_views_pixel_identical']} "
              f"max_normal_delta={normal_delta:.3g}", flush=True)

    passed = len(receipt["arms"]) == 3 and all(v["all_views_pixel_identical"] for v in receipt["arms"].values())
    receipt["status"] = "attribute_identity_pass" if passed else "attribute_identity_fail"
    receipt["decision"] = "proceed_to_attribute_preserving_direction_gate" if passed else "stop_and_audit_importer"
    write_path = RECEIPT.with_suffix(".json.tmp")
    write_path.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n",
                          encoding="utf-8", newline="\n")
    write_path.replace(RECEIPT)
    print(json.dumps({"status": receipt["status"], "decision": receipt["decision"],
                      "arms": {key: value["all_views_pixel_identical"]
                               for key, value in receipt["arms"].items()}}, indent=2))


if __name__ == "__main__":
    main()
