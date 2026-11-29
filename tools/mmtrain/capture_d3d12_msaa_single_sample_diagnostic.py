#!/usr/bin/env python3
"""Capture each hardware MSAA sample's shaded contribution separately."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path

import numpy as np
import wgpu

from bench_component_gpu import Offscreen, RASTER_SHADER, select_adapter
from bench_contour_priority_aa import upload
from bench_cluster_dag_multicut_final_msaa import camera_matrix
from capture_cpu_msaa_surrogate_parity import SIZE

ROOT = Path(__file__).resolve().parents[2]
HIGH_SIZE = SIZE * 2


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make_pipeline(device, mask):
    module = device.create_shader_module(code=RASTER_SHADER)
    return device.create_render_pipeline(
        layout="auto",
        vertex={"module": module, "entry_point": "vertex_main",
                "constants": {"columns": 1}, "buffers": [{
                    "array_stride": 24,
                    "attributes": [
                        {"format": "float32x3", "offset": 0, "shader_location": 0},
                        {"format": "float32x3", "offset": 12, "shader_location": 1},
                    ],
                }]},
        fragment={"module": module, "entry_point": "fragment_main",
                  "targets": [{"format": "rgba8unorm"}]},
        depth_stencil={"format": "depth32float", "depth_write_enabled": True,
                       "depth_compare": "less"},
        primitive={"topology": "triangle-list", "cull_mode": "none"},
        multisample={"count": 4, "mask": mask},
    )


def render(raster, mesh):
    encoder = raster.device.create_command_encoder()
    raster.encode(encoder, mesh, "msaa4")
    raster.device.queue.submit([encoder.finish()])
    payload = raster.device.queue.read_texture(
        {"texture": raster.output},
        {"bytes_per_row": 4 * raster.width, "rows_per_image": raster.height},
        (raster.width, raster.height, 1))
    # Resolve divides by four. Decode the single enabled sample's contribution.
    return np.frombuffer(payload, dtype=np.uint8).reshape(
        raster.height, raster.width, 4)[..., 0].astype(np.float32) * (4.0 / 255.0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--pattern-receipt", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    prior = json.loads(args.prior_receipt.read_text(encoding="utf-8"))
    pattern = json.loads(args.pattern_receipt.read_text(encoding="utf-8"))
    if pattern.get("status") != "sample_positions_measured":
        raise ValueError("Measured sample positions are required")
    if digest(args.geometry) != prior["geometry_sha256"] or digest(args.source) != prior["source_sha256"]:
        raise ValueError("Source or geometry hash differs from pinned inputs")

    arrays = np.load(args.geometry, allow_pickle=False)
    source_mesh_data = (arrays["source_positions"].astype(np.float32),
                        arrays["source_faces"].astype(np.uint32))
    candidate_mesh_data = (arrays["cut_02286_baseline_fit"].astype(np.float32),
                           arrays["cut_02286_baseline_faces"].astype(np.uint32))
    adapter = select_adapter("Intel(R) Iris(R) Xe Graphics", "D3D12")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    low, high = Offscreen(device, SIZE, SIZE, 1, False), Offscreen(device, HIGH_SIZE, HIGH_SIZE, 1, False)
    source_mesh = upload(device, *source_mesh_data)
    candidate_mesh = upload(device, *candidate_mesh_data)
    captures = {}
    view_indices = (0, 4, 8, 12, 16, 20)
    all_views = next(c for c in prior["cuts"] if c["face_count"] == 2286)
    all_views = all_views["means_and_per_view"]["views"]
    selected_views = [all_views[index] for index in view_indices]
    for sample in range(4):
        pipeline = make_pipeline(device, 1 << sample)
        low.raster_msaa = pipeline
        high.raster_msaa = pipeline
        source_rows, candidate_rows = [], []
        for view_index, view in zip(view_indices, selected_views):
            buffers = [camera_matrix(low, view["basis"]),
                       camera_matrix(high, view["basis"])]
            src = render(high, source_mesh)
            src = src.reshape(SIZE, 2, SIZE, 2).mean(axis=(1, 3))
            cand = render(low, candidate_mesh)
            source_rows.append(src.astype(np.float32))
            candidate_rows.append(cand.astype(np.float32))
            for buffer in buffers:
                buffer.destroy()
        captures[f"gpu_source_sample_{sample}"] = np.stack(source_rows)
        captures[f"gpu_candidate_sample_{sample}"] = np.stack(candidate_rows)

    for vertices, indices, _ in (source_mesh, candidate_mesh):
        vertices.destroy()
        indices.destroy()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive = args.out.with_suffix(".npz")
    np.savez_compressed(archive, **captures)
    result = {
        "status": "capture_complete",
        "backend": "Intel Iris Xe D3D12, one 4x-MSAA sample bit per render pass",
        "source_sha256": digest(args.source),
        "geometry_sha256": digest(args.geometry),
        "prior_receipt_sha256": digest(args.prior_receipt),
        "pattern_receipt_sha256": digest(args.pattern_receipt),
        "protocol_sha256": digest(args.protocol),
        "script_sha256": digest(Path(__file__)),
        "shader_sha256": hashlib.sha256(RASTER_SHADER.encode()).hexdigest(),
        "capture_archive_sha256": digest(archive),
        "capture_archive_bytes": archive.stat().st_size,
        "adapter": dict(adapter.info),
        "wgpu_version": importlib.metadata.version("wgpu"),
        "sample_masks": [1, 2, 4, 8], "view_indices": list(view_indices),
        "resolution": [SIZE, SIZE], "source_reference_resolution": [HIGH_SIZE, HIGH_SIZE],
        "decode": "single enabled sample contribution = resolved rgba8unorm red * 4",
        "captures": sorted(captures),
        "limits": ["diagnostic only", "not image-quality or gradient evidence"],
    }
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "samples": 4,
                      "views_per_sample": 6, "archive_bytes": result["capture_archive_bytes"]}))


if __name__ == "__main__":
    main()
