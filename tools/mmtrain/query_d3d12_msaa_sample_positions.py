#!/usr/bin/env python3
"""Infer D3D12 MSAA sample coordinates from per-sample edge coverage."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

import wgpu

SHADER = r"""
struct Probe { edge: f32, axis: u32, width: f32, height: f32 };
@group(0) @binding(0) var<uniform> probe: Probe;

@vertex fn vs(@builtin(vertex_index) index: u32) -> @builtin(position) vec4f {
    let edge_x = 2.0 * probe.edge / probe.width - 1.0;
    let edge_y = 1.0 - 2.0 * probe.edge / probe.height;
    var xy: array<vec2f, 6>;
    if (probe.axis == 0u) {
        xy = array<vec2f, 6>(vec2f(-1.0, -1.0), vec2f(edge_x, -1.0),
                             vec2f(-1.0, 1.0), vec2f(-1.0, 1.0),
                             vec2f(edge_x, -1.0), vec2f(edge_x, 1.0));
    } else {
        xy = array<vec2f, 6>(vec2f(-1.0, 1.0), vec2f(1.0, 1.0),
                             vec2f(-1.0, edge_y), vec2f(-1.0, edge_y),
                             vec2f(1.0, 1.0), vec2f(1.0, edge_y));
    }
    return vec4f(xy[index], 0.0, 1.0);
}

@fragment fn fs() -> @location(0) vec4f {
    return vec4f(1.0, 1.0, 1.0, 1.0);
}
"""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    adapters = list(wgpu.gpu.enumerate_adapters_sync())
    adapter = next((a for a in adapters
                    if "Iris(R) Xe" in a.info.get("device", "")
                    and a.info.get("backend_type") == "D3D12"
                    and a.info.get("adapter_type") == "IntegratedGPU"), None)
    if adapter is None:
        raise RuntimeError(f"Required Iris Xe D3D12 adapter missing: {[dict(a.info) for a in adapters]}")
    device = adapter.request_device_sync()

    size = 8
    probe_pixel = 4
    output = device.create_texture(
        size=(size, size, 1), format="rgba8unorm",
        usage=wgpu.TextureUsage.RENDER_ATTACHMENT | wgpu.TextureUsage.COPY_SRC)
    msaa = device.create_texture(
        size=(size, size, 1), sample_count=4, format="rgba8unorm",
        usage=wgpu.TextureUsage.RENDER_ATTACHMENT)
    module = device.create_shader_module(code=SHADER)
    uniform = device.create_buffer(
        size=16,
        usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
    bind_group_layout = device.create_bind_group_layout(entries=[{
            "binding": 0,
            "visibility": wgpu.ShaderStage.VERTEX,
            "buffer": {"type": "uniform"},
        }])
    bind_group = device.create_bind_group(
        layout=bind_group_layout,
        entries=[{"binding": 0, "resource": {"buffer": uniform}}])
    pipeline_layout = device.create_pipeline_layout(bind_group_layouts=[bind_group_layout])
    sample_pipelines = {
        sample: device.create_render_pipeline(
            layout=pipeline_layout,
            vertex={"module": module, "entry_point": "vs"},
            fragment={"module": module, "entry_point": "fs",
                      "targets": [{"format": "rgba8unorm"}]},
            primitive={"topology": "triangle-list", "cull_mode": "none"},
            multisample={"count": 4, "mask": 1 << sample,
                         "alpha_to_coverage_enabled": False})
        for sample in range(4)
    }

    def covered(axis: int, sample: int, edge: float) -> tuple[bool, int]:
        device.queue.write_buffer(uniform, 0,
                                  struct.pack("<fIff", edge, axis, size, size))
        # One active coverage sample makes the resolve red byte zero or ~64.
        encoder = device.create_command_encoder()
        render = encoder.begin_render_pass(color_attachments=[{
            "view": msaa.create_view(), "resolve_target": output.create_view(),
            "load_op": "clear", "store_op": "discard",
            "clear_value": (0.0, 0.0, 0.0, 0.0),
        }])
        render.set_pipeline(sample_pipelines[sample])
        render.set_bind_group(0, bind_group)
        render.draw(6)
        render.end()
        device.queue.submit([encoder.finish()])
        data = memoryview(device.queue.read_texture(
            {"texture": output},
            {"bytes_per_row": 4 * size, "rows_per_image": size},
            (size, size, 1))).tobytes()
        red = data[(probe_pixel * size + probe_pixel) * 4]
        return red > 0, red

    rows = []
    for axis, name in ((0, "x"), (1, "y")):
        for sample in range(4):
            lo, hi = probe_pixel, probe_pixel + 1.0
            lo_covered, lo_byte = covered(axis, sample, lo - 0.25)
            hi_covered, hi_byte = covered(axis, sample, hi + 0.25)
            if lo_covered or not hi_covered:
                raise RuntimeError(
                    f"Coverage bracket failed for axis={name}, sample={sample}: "
                    f"low=({lo_covered},{lo_byte}), high=({hi_covered},{hi_byte})")
            trace = []
            for _ in range(12):
                mid = (lo + hi) / 2
                is_covered, red = covered(axis, sample, mid)
                trace.append({"edge_px": mid, "resolved_red": red,
                              "covered": is_covered})
                if is_covered:
                    hi = mid
                else:
                    lo = mid
            rows.append({"axis": name, "sample_index": sample,
                         "subpixel_coordinate_px": (lo + hi) / 2 - probe_pixel,
                         "transition_interval_px": [lo - probe_pixel,
                                                    hi - probe_pixel],
                         "bracket_low_resolved_red": lo_byte,
                         "bracket_high_resolved_red": hi_byte,
                         "binary_search": trace})

    coords = {axis: [row["subpixel_coordinate_px"] for row in rows
                     if row["axis"] == axis] for axis in ("x", "y")}
    distinct = all(len({round(x, 3) for x in coords[axis]}) == 4
                   for axis in ("x", "y"))
    in_pixel = all(0.0 < x < 1.0 for axis in coords for x in coords[axis])
    positions_measured = distinct and in_pixel
    result = {
        "status": "sample_positions_measured" if positions_measured else "sample_position_probe_failed",
        "protocol_sha256": sha256(args.protocol.read_bytes()),
        "script_sha256": sha256(Path(__file__).read_bytes()),
        "shader_sha256": sha256(SHADER.encode("utf-8")),
        "adapter": dict(adapter.info),
        "wgpu_version": __import__("importlib.metadata", fromlist=["version"]).version("wgpu"),
        "sample_count": 4,
        "probe_pixel_xy": [probe_pixel, probe_pixel],
        "edge_search_iterations": 12,
        "coverage_bracket_px": [probe_pixel - 0.25, probe_pixel + 1.25],
        "rows": rows,
        "positions_measured": positions_measured,
        "limits": ["inferred from 4x raster coverage transitions",
                   "transition precision limited by raster edge quantization",
                   "not CPU parity or gradient validation"],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "positions_px": coords,
                      "adapter": dict(adapter.info), "out": str(args.out)}))
    if not positions_measured:
        raise RuntimeError("Could not uniquely infer all four sample positions")


if __name__ == "__main__":
    main()
