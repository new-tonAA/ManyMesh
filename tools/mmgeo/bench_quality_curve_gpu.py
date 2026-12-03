#!/usr/bin/env python3
"""Measure a small quality/cost curve on the pinned Iris Xe adapter."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import wgpu
from skimage.metrics import structural_similarity


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
from bench_component_gpu import Offscreen, select_adapter  # noqa: E402
from gray_flip import gray_flip  # noqa: E402


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_ply(path):
    raw = path.read_bytes()
    marker = b"end_header"
    marker_at = raw.find(marker)
    if marker_at < 0:
        raise ValueError(f"missing PLY header: {path}")
    end = marker_at + len(marker)
    # Consume exactly the header's line ending.  Skipping every leading CR/LF
    # byte is incorrect for binary PLY: the first vertex float may legitimately
    # begin with 0x0a or 0x0d.
    if raw[end:end + 2] == b"\r\n":
        end += 2
    elif raw[end:end + 1] in (b"\n", b"\r"):
        end += 1
    else:
        raise ValueError(f"missing PLY header line ending: {path}")
    lines = raw[:marker_at].decode("ascii").splitlines()
    vertex_index = next(index for index, line in enumerate(lines)
                        if line.startswith("element vertex"))
    face_index = next(index for index, line in enumerate(lines)
                      if line.startswith("element face"))
    vertex_count = int(lines[vertex_index].split()[2])
    face_count = int(lines[face_index].split()[2])
    vertex_properties = sum(line.startswith("property float")
                            for line in lines[vertex_index + 1:face_index])
    face_extra_uints = sum(line.startswith("property uint")
                           for line in lines[face_index + 1:])
    if b"format binary_little_endian 1.0" not in raw[:marker_at]:
        raise ValueError("only binary little-endian PLY is supported")
    if vertex_properties < 6:
        raise ValueError(f"expected position and normal properties: {path}")
    vertex_data = np.frombuffer(raw, dtype="<f4", count=vertex_count * vertex_properties,
                                offset=end).reshape(vertex_count, vertex_properties)
    vertices = np.ascontiguousarray(vertex_data[:, :6])
    face_offset = end + vertex_count * vertex_properties * 4
    record = np.dtype([("count", "u1"), ("index", "<u4", (3,)),
                       ("extra", "<u4", (face_extra_uints,))])
    faces = np.frombuffer(raw, dtype=record, count=face_count, offset=face_offset)
    if not np.all(faces["count"] == 3):
        raise ValueError(f"non-triangle face in {path}")
    indices = np.ascontiguousarray(faces["index"]).ravel()
    return np.ascontiguousarray(vertices), indices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append", required=True,
                        metavar="LABEL=PLY")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", default="Iris(R) Xe")
    parser.add_argument("--backend", default="D3D12")
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--batches", type=int, default=3)
    args = parser.parse_args()
    if args.frames < 2 or args.batches < 1:
        parser.error("frames must be >= 2 and batches must be positive")

    entries = []
    for value in args.candidate:
        label, path = value.split("=", 1)
        entries.append((label, Path(path)))
    adapter = select_adapter(args.device, args.backend)
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    offscreen = Offscreen(device, args.size, args.size, 1, False)
    meshes = {}
    gpu_buffers = []
    for label, path in entries:
        vertices, indices = load_ply(path)
        vb = device.create_buffer_with_data(data=vertices, usage=wgpu.BufferUsage.VERTEX)
        ib = device.create_buffer_with_data(data=indices, usage=wgpu.BufferUsage.INDEX)
        meshes[label] = (vb, ib, len(indices))
        gpu_buffers.extend((vb, ib))

    timing = {}
    images = {}
    for label, _ in entries:
        samples = []
        for _ in range(args.batches):
            result, _ = offscreen.run(meshes[label], "msaa4", args.frames, False)
            samples.extend(result["gpuMs"])
        _, captured = offscreen.run(meshes[label], "msaa4", 1, True)
        timing[label] = {"gpu_ms_samples": samples,
                         "p50_ms": float(np.median(samples)),
                         "p95_ms": float(np.percentile(samples, 95))}
        images[label] = captured

    reference_label = entries[0][0]
    reference = images[reference_label]
    rows = []
    for label, path in entries:
        candidate = images[label]
        difference = reference.astype(np.float64) - candidate.astype(np.float64)
        mse = float(np.mean((difference / 255.0) ** 2))
        ref_coverage = reference > 3
        cand_coverage = candidate > 3
        rows.append({
            "label": label,
            "mesh_sha256": sha256(path),
            "faces": int(load_ply(path)[1].size // 3),
            "p50_gpu_ms": timing[label]["p50_ms"],
            "p95_gpu_ms": timing[label]["p95_ms"],
            "psnr_db": (float(10.0 * np.log10(1.0 / mse)) if mse else float("inf")),
            "ssim": float(structural_similarity(reference, candidate, data_range=255)),
            "ldr_flip": gray_flip(reference, candidate),
            "silhouette_xor_fraction": float(np.mean(ref_coverage != cand_coverage)),
        })
    baseline_ms = rows[0]["p50_gpu_ms"]
    for row in rows:
        row["relative_p50_gpu_ms"] = row["p50_gpu_ms"] / baseline_ms

    report = {
        "status": "hardware_quality_cost_curve",
        "adapter": dict(adapter.info),
        "wgpu_version": wgpu.__version__,
        "size": [args.size, args.size], "frames": args.frames, "batches": args.batches,
        "reference": reference_label,
        "candidates": rows,
        "limitations": [
            "single pirate development asset and one fixed camera",
            "quality is grayscale and not held-out evidence",
            "Iris Xe desktop only; not a phone or power result",
        ],
        "script_sha256": sha256(Path(__file__)),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "adapter": report["adapter"],
                      "candidates": rows}, indent=2))
    for buffer in gpu_buffers:
        buffer.destroy()


if __name__ == "__main__":
    main()
