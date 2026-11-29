"""Prospective equal-GPU-budget screen from the surviving OBJ/index inputs.

This deliberately does not emulate the missing historical preparation wrapper.
It rebuilds source, QEM, and whole-mesh meshoptimizer buffers from the preserved
stock OBJ files, then evaluates them beside the preserved cluster cuts.
"""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import tempfile
import time

import fast_simplification
import numpy as np
import wgpu
from PIL import Image

import bench_mixed_scenes as shared
from bench_component_gpu import select_adapter
from bench_mixed_scenes import (SceneRaster, SceneReference, gpu_mesh, run_view,
                                scene_instances)


ROOT = Path(__file__).resolve().parents[2]
STOCK = ROOT / "out/mixed-scene/stock"
SOURCE_RECEIPT = ROOT / "out/mixed-scene/baseline-720p.json"
CUT_RECEIPT = STOCK / "cluster-cuts.json"
MESHOPT = ROOT / "tools/mmtrain/meshopt_simplify.cjs"
BEVY = ROOT / "out/deps/bevy-smaa"
OUT_DEFAULT = ROOT / "out/equal-gpu-reconstructed-20261128/result.json"
CAPTURE_DEFAULT = ROOT / "out/equal-gpu-reconstructed-20261128/captures"

SETTINGS = (
    ("source-native", "source", None),
    ("source-msaa4", "source", "msaa4"),
    ("source-smaa", "source", "smaa"),
    ("source-linear", "source", "linear"),
    ("source-cubic", "source", "cubic"),
    ("qem-msaa4", "qem", "msaa4"),
    # The existing shared runner calls this arm "parts"; this new receipt
    # explicitly identifies it as whole-mesh meshoptimizer.
    ("meshopt-msaa4", "parts", "msaa4"),
    ("cluster1-msaa4", "cluster1", "msaa4"),
    ("cluster2-msaa4", "cluster2", "msaa4"),
)
TIME_SCREEN_SETTINGS = (
    ("source-native", "source", None),
    ("source-msaa4", "source", "msaa4"),
    ("source-smaa", "source", "smaa"),
    ("source-linear", "source", "linear"),
    ("source-cubic", "source", "cubic"),
    ("qem-msaa4", "qem", "msaa4"),
    ("meshopt-msaa4", "parts", "msaa4"),
    ("cluster1-msaa4", "cluster1", "msaa4"),
    ("cluster2-msaa4", "cluster2", "msaa4"),
)
INSTANCE_MIX_SETTINGS = TIME_SCREEN_SETTINGS + (
    ("mix10-msaa4", "mix10", "msaa4"),
    ("mix20-msaa4", "mix20", "msaa4"),
    ("mix30-msaa4", "mix30", "msaa4"),
)


def sha_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def binary_ply_bytes(vertex_data, flat_indices):
    vertices = np.ascontiguousarray(vertex_data, dtype="<f4").reshape(-1, 6)
    faces = np.asarray(flat_indices, dtype="<u4").reshape(-1, 3)
    header = ("ply\nformat binary_little_endian 1.0\n"
              f"element vertex {len(vertices)}\n"
              "property float x\nproperty float y\nproperty float z\n"
              "property float nx\nproperty float ny\nproperty float nz\n"
              f"element face {len(faces)}\n"
              "property list uchar int vertex_indices\nend_header\n").encode("ascii")
    face_records = np.empty((len(faces), 13), dtype=np.uint8)
    face_records[:, 0] = 3
    face_records[:, 1:] = faces.astype("<i4", copy=False).view(np.uint8).reshape(-1, 12)
    return header + vertices.tobytes() + face_records.tobytes()


def load_obj(path):
    positions, normals, faces = [], [], []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("v "):
            positions.append(tuple(float(x) for x in line.split()[1:4]))
        elif line.startswith("vn "):
            normals.append(tuple(float(x) for x in line.split()[1:4]))
        elif line.startswith("f "):
            tokens = line.split()[1:]
            if len(tokens) != 3:
                raise ValueError(f"Non-triangle face at {path}:{line_number}")
            row = []
            for token in tokens:
                fields = token.split("/")
                if len(fields) != 3 or not fields[0] or not fields[2]:
                    raise ValueError(f"Expected v/vt/vn face indices at {path}:{line_number}")
                vertex = int(fields[0]) - 1
                normal = int(fields[2]) - 1
                if vertex != normal:
                    raise ValueError(f"Non-identity normal index at {path}:{line_number}")
                row.append(vertex)
            faces.append(row)
    positions = np.asarray(positions, dtype=np.float64)
    normals = np.asarray(normals, dtype=np.float64)
    faces = np.asarray(faces, dtype=np.uint32)
    if positions.ndim != 2 or positions.shape[1] != 3 or normals.shape != positions.shape:
        raise ValueError(f"Unexpected vertex/normal arrays in {path}")
    if not len(faces) or int(faces.max()) >= len(positions):
        raise ValueError(f"Empty or out-of-range faces in {path}")
    center = (positions.min(axis=0) + positions.max(axis=0)) * 0.5
    positions -= center
    radius = float(np.linalg.norm(positions, axis=1).max())
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError(f"Invalid bounding radius in {path}")
    positions = (positions / radius).astype(np.float32)
    normals /= np.maximum(1e-30, np.linalg.norm(normals, axis=1, keepdims=True))
    normals = normals.astype(np.float32)
    return positions, normals, faces


def vertex_normals(positions, faces):
    points = positions[faces]
    area_normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    normals = np.zeros_like(positions, dtype=np.float64)
    for corner in range(3):
        np.add.at(normals, faces[:, corner], area_normals)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    normals /= np.maximum(lengths, 1e-30)
    return normals.astype(np.float32)


def compact_mesh(positions, faces):
    used, inverse = np.unique(np.asarray(faces, dtype=np.int64).reshape(-1), return_inverse=True)
    compact_positions = np.asarray(positions, dtype=np.float32)[used]
    compact_faces = inverse.reshape(-1, 3).astype(np.uint32)
    normals = vertex_normals(compact_positions.astype(np.float64), compact_faces)
    vertices = np.ascontiguousarray(np.column_stack((compact_positions, normals)), dtype=np.float32)
    return vertices, compact_faces.ravel()


def topology_summary(vertex_data, flat_indices):
    positions = np.asarray(vertex_data, dtype=np.float64).reshape(-1, 6)[:, :3]
    indices = np.asarray(flat_indices, dtype=np.int64).reshape(-1, 3)
    _, welded = np.unique(positions, axis=0, return_inverse=True)
    faces = welded[indices]
    points = positions[faces]
    area2 = np.linalg.norm(np.cross(points[:, 1] - points[:, 0],
                                    points[:, 2] - points[:, 0]), axis=1)
    repeated = int(np.count_nonzero((faces[:, 0] == faces[:, 1]) |
                                   (faces[:, 1] == faces[:, 2]) |
                                   (faces[:, 2] == faces[:, 0])))
    duplicate = len(faces) - len(np.unique(np.sort(faces, axis=1), axis=0))
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
    edges.sort(axis=1)
    _, incidence = np.unique(edges, axis=0, return_counts=True)
    return {"faces": int(len(faces)), "repeated_vertex_faces": repeated,
            "duplicate_faces": int(duplicate), "degenerate_faces": int(np.count_nonzero(area2 <= 1e-18)),
            "nonmanifold_edges": int(np.count_nonzero(incidence > 2)),
            "boundary_edges": int(np.count_nonzero(incidence == 1))}


def boundary_edge_signature(vertex_data, flat_indices):
    positions = np.asarray(vertex_data, dtype=np.float32).reshape(-1, 6)[:, :3]
    faces = np.asarray(flat_indices, dtype=np.int64).reshape(-1, 3)
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
    edge_positions = positions[edges].view(np.uint32).reshape(-1, 2, 3)
    ordered = np.sort(edge_positions, axis=1)
    keys, counts = np.unique(ordered.reshape(-1, 6), axis=0, return_counts=True)
    return frozenset(tuple(int(x) for x in key) for key in keys[counts == 1])


def meshopt_indices(positions, faces, target, temp_root):
    attempts = []
    with tempfile.TemporaryDirectory(prefix="mm-equal-budget-", dir=temp_root) as temporary:
        source = Path(temporary) / "input.json"
        output = Path(temporary) / "output.json"
        for requested in sorted({max(1, target + d) for d in range(-8, 9)}):
            source.write_text(json.dumps({
                "positions": np.asarray(positions, dtype=np.float32).tolist(),
                "triangles": np.asarray(faces, dtype=np.uint32).reshape(-1, 3).tolist(),
                "targetTriangles": requested,
                "targetError": 1e6,
            }), encoding="utf-8")
            completed = subprocess.run(
                ["node", str(MESHOPT), str(source), str(output)], capture_output=True,
                text=True, check=False, timeout=180)
            if completed.returncode:
                raise RuntimeError(completed.stderr[-1200:])
            result = json.loads(output.read_text(encoding="utf-8"))
            attempts.append(result)
            if result["outputTriangles"] == target:
                return np.asarray(result["indices"], dtype=np.uint32), attempts
    best = min(attempts, key=lambda row: (abs(row["outputTriangles"] - target), row["error"]))
    return np.asarray(best["indices"], dtype=np.uint32), attempts


def run_view_with_mixes(raster, reference, plans, eye, frames, batches, label,
                        retries, captures, settings):
    """Run the shared capture protocol and retain images for every mix arm."""
    raster.camera_at(eye)
    reference.camera_at(eye)

    def run(mode_name, kind, configuration, n, capture, stage):
        call = lambda: raster.run(plans[kind], configuration, n, capture)
        stats, image = shared.checked_run(call, retries,
                                          f"{label}/{mode_name}/{stage}")
        return stats["gpuMs"], image

    rows = {mode: {"gpu_ms": []} for mode, _, _ in settings}
    for mode, kind, opt in settings:
        run(mode, kind, opt, 8, False, "precondition")
    for batch in range(batches):
        start = 4 * batch % len(settings)
        order = settings[start:] + settings[:start]
        for mode, kind, opt in order:
            elapsed, _ = run(mode, kind, opt, frames, False,
                             f"batch-{batch + 1}")
            rows[mode]["gpu_ms"].extend(elapsed)

    _, high = shared.checked_run(
        lambda: reference.run(plans["source"], "msaa4", 1, True), retries,
        f"{label}/reference")
    ref = shared.linear_gray_to_srgb(
        high.reshape(raster.height, 2, raster.width, 2).mean(axis=(1, 3)))
    source_coverage = None
    for mode, kind, opt in settings:
        _, image = run(mode, kind, opt, 1, True, "capture")
        srgb = shared.linear_gray_to_srgb(image)
        rows[mode]["image_sha256"] = shared.sha(image.tobytes())
        rows[mode]["quality"] = shared.score(ref, srgb)
        rows[mode]["silhouette_xor_fraction"] = float(
            np.mean((image > 0) != (ref > 0)))
        if mode == "source-native":
            source_coverage = image > 0
        if captures is not None and (mode in (
                "source-msaa4", "qem-msaa4", "parts-msaa4", "cluster2-msaa4")
                or mode.startswith("mix")):
            Image.fromarray(srgb).save(captures / f"{mode}.png")

    occupancy = np.zeros(ref.shape, dtype=np.uint8)
    group_pixels = []
    for index, draw in enumerate(plans["source"]):
        _, image = shared.checked_run(
            lambda draw=draw: raster.run([draw], None, 1, True), retries,
            f"{label}/group-{index}")
        active = image > 0
        occupancy += active
        group_pixels.append(int(active.sum()))
    if not np.array_equal(source_coverage, occupancy > 0):
        raise ValueError(f"Grouped source coverage differs from combined draw: {label}")
    if captures is not None:
        Image.fromarray(ref).save(captures / "reference.png")
    return {"eye": eye, "reference_srgb_sha256": shared.sha(ref.tobytes()),
            "coverage_pixels": int(source_coverage.sum()),
            "group_coverage_pixels": group_pixels,
            "cross_asset_overlap_pixels": int((occupancy > 1).sum()),
            "modes": rows}


def select_instance_mix_budgets(groups, asset_receipts):
    """Greedily choose cluster1 instances to meet 10/20/30% face savings."""
    source_faces = sum(asset_receipts[asset]["source_face_count"] * len(transforms)
                       for asset, transforms in groups.items())
    candidates = []
    for asset, transforms in groups.items():
        saved = (asset_receipts[asset]["source_face_count"]
                 - asset_receipts[asset]["cluster1_face_count"])
        if saved <= 0:
            raise ValueError(f"cluster1 does not reduce faces for {asset}")
        for instance_index in range(len(transforms)):
            candidates.append((saved, asset, instance_index))
    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))

    selections = {}
    for target in (0.10, 0.20, 0.30):
        chosen = []
        removed = 0
        for saved, asset, instance_index in candidates:
            if removed / source_faces >= target:
                break
            chosen.append((asset, instance_index))
            removed += saved
        selections[f"mix{int(target * 100)}"] = {
            "target_face_reduction": target,
            "source_faces": source_faces,
            "removed_faces": removed,
            "actual_face_reduction": removed / source_faces,
            "coarsened_instances": [
                {"asset": asset, "instance_index": index}
                for asset, index in chosen],
        }
    return selections


def data_has_cluster1_eligibility(data):
    return (data["no_new_topology_defects"]["cluster1"]
            and data["cluster1_topology_recomputed"]["boundary_edges"]
            <= data["source_topology_recomputed"]["boundary_edges"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT_DEFAULT)
    parser.add_argument("--captures", type=Path, default=CAPTURE_DEFAULT)
    parser.add_argument("--frames", type=int, default=24)
    parser.add_argument("--batches", type=int, default=3)
    parser.add_argument("--first-view", action="store_true")
    parser.add_argument("--prepare-only", action="store_true",
                        help="rebuild source and simplifier arms without rendering/scoring")
    parser.add_argument("--time-screen", action="store_true",
                        help="prospective equal-GPU-time source-AA versus stock-cluster screen")
    parser.add_argument("--instance-mix-screen", action="store_true",
                        help="prospective per-instance cluster1/source budget screen")
    args = parser.parse_args()
    if args.frames < 1 or args.batches < 1:
        parser.error("frames and batches must be positive")
    if args.time_screen and args.instance_mix_screen:
        parser.error("--time-screen and --instance-mix-screen are mutually exclusive")

    receipt_data = SOURCE_RECEIPT.read_bytes()
    receipt = json.loads(receipt_data)
    cuts_data = CUT_RECEIPT.read_bytes()
    cuts = json.loads(cuts_data)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    source_by_asset = {}
    buffer_cpu = {}
    for asset, info in receipt["assets"].items():
        source_path = STOCK / asset / "input.obj"
        raw_source = source_path.read_bytes()
        positions, normals, faces = load_obj(source_path)
        expected = info["geometry"]["source"]
        if len(positions) != expected["vertices"] or len(faces) != expected["faces"]:
            raise ValueError(f"Source count mismatch: {asset}")
        stock = cuts["assets"][asset]
        if len(faces) != stock["source_faces"]:
            raise ValueError(f"Stock source face count mismatch: {asset}")
        source_vertices = np.ascontiguousarray(np.column_stack((positions, normals)), dtype=np.float32)
        source_indices = np.ascontiguousarray(faces.ravel(), dtype=np.uint32)
        entry = {"source": (source_vertices, source_indices)}
        for depth in (1, 2):
            kind = f"cluster{depth}"
            cut = stock["cuts"][kind]
            index_path = STOCK / asset / f"cluster-depth{depth}.npy"
            payload = index_path.read_bytes()
            indices = np.load(index_path, allow_pickle=False)
            if (sha_bytes(payload) != cut["sha256"] or indices.dtype != np.uint32
                    or indices.shape != (3 * cut["count"],) or indices.max() >= len(positions)):
                raise ValueError(f"Invalid stock index data: {asset}/{kind}")
            entry[kind] = (source_vertices, indices)

        target = stock["cuts"]["cluster2"]["count"]
        qem_positions, qem_faces = fast_simplification.simplify(
            positions, faces.astype(np.int32), target_count=target, preserve_border=False)
        qem_vertices, qem_indices = compact_mesh(qem_positions, qem_faces)
        meshopt_flat, attempts = meshopt_indices(positions, faces, target, args.out.parent)
        meshopt_vertices, meshopt_indices_compact = compact_mesh(positions, meshopt_flat)
        entry["qem"] = (qem_vertices, qem_indices)
        entry["parts"] = (meshopt_vertices, meshopt_indices_compact)
        buffer_cpu[asset] = entry
        source_summary = topology_summary(source_vertices, source_indices)
        cluster1_summary = topology_summary(source_vertices, entry["cluster1"][1])
        qem_summary = topology_summary(qem_vertices, qem_indices)
        meshopt_summary = topology_summary(meshopt_vertices, meshopt_indices_compact)
        cluster2_indices = entry["cluster2"][1]
        cluster_summary = topology_summary(
            source_vertices, cluster2_indices)
        source_boundary = boundary_edge_signature(source_vertices, source_indices)
        boundary_equal = {
            "qem": boundary_edge_signature(qem_vertices, qem_indices) == source_boundary,
            "meshopt": boundary_edge_signature(meshopt_vertices, meshopt_indices_compact) == source_boundary,
            "cluster2": boundary_edge_signature(source_vertices, cluster2_indices) == source_boundary,
        }
        source_defects = {key: source_summary[key] for key in (
            "repeated_vertex_faces", "duplicate_faces", "degenerate_faces", "nonmanifold_edges")}
        no_new_defects = {
            kind: all(summary[key] <= source_defects[key] for key in source_defects)
            for kind, summary in (("cluster1", cluster1_summary),
                                  ("qem", qem_summary), ("meshopt", meshopt_summary),
                                  ("cluster2", cluster_summary))
        }
        exact_counts = all(count == target for count in (
            len(qem_indices) // 3, len(meshopt_indices_compact) // 3,
            len(cluster2_indices) // 3))
        source_by_asset[asset] = {
            "license": info["provenance"]["license"],
            "source_url": info["provenance"]["source"],
            "source_mesh": info["provenance"]["mesh"],
            "buffer_sha256": info["provenance"]["buffers"],
            "input_obj_sha256": sha_bytes(raw_source),
            "source_geometry_sha256_from_receipt": expected["sha256"],
            "source_reconstructed_ply_sha256": sha_bytes(binary_ply_bytes(source_vertices, source_indices)),
            "source_reconstructed_ply_matches_receipt": (
                sha_bytes(binary_ply_bytes(source_vertices, source_indices)) == expected["sha256"]),
            "source_vertex_count": len(positions), "source_face_count": len(faces),
            "cluster1_face_count": stock["cuts"]["cluster1"]["count"],
            "cluster2_face_count": target,
            "qem_face_count": len(qem_indices) // 3,
            "meshopt_face_count": len(meshopt_indices_compact) // 3,
            "source_topology_recomputed": source_summary,
            "cluster1_topology_recomputed": cluster1_summary,
            "qem_topology_recomputed": qem_summary,
            "meshopt_topology_recomputed": meshopt_summary,
            "cluster2_topology_recomputed": cluster_summary,
            "boundary_edge_set_equal_to_source": boundary_equal,
            "no_new_topology_defects": no_new_defects,
            "exact_face_count_match_at_cluster2_budget": exact_counts,
            "strict_exact_face_topology_boundary_eligible": (
                exact_counts and all(boundary_equal.values())
                and all(no_new_defects[kind] for kind in ("qem", "meshopt", "cluster2"))),
            "meshopt_target_search": attempts,
            "normalized_geometry_sha256": sha_bytes(source_vertices.tobytes() + source_indices.tobytes()),
        }

    strict_assets = sorted(asset for asset, data in source_by_asset.items()
                           if data["strict_exact_face_topology_boundary_eligible"])
    time_screen_assets = sorted(
        asset for asset, data in source_by_asset.items()
        if data["no_new_topology_defects"]["cluster2"]
        and data["cluster2_topology_recomputed"]["boundary_edges"]
        <= data["source_topology_recomputed"]["boundary_edges"])
    instance_mix_assets = sorted(
        asset for asset in time_screen_assets
        if data_has_cluster1_eligibility(source_by_asset[asset]))
    if args.instance_mix_screen:
        screen_assets = instance_mix_assets
        screen_settings = INSTANCE_MIX_SETTINGS
    elif args.time_screen:
        screen_assets = time_screen_assets
        screen_settings = TIME_SCREEN_SETTINGS
    else:
        screen_assets = strict_assets
        screen_settings = SETTINGS
    instance_mix_preflight = {}
    if args.instance_mix_screen or args.prepare_only:
        for scene in shared.SCENES:
            groups, _ = scene_instances(scene)
            groups = {asset: instances for asset, instances in groups.items()
                      if asset in instance_mix_assets}
            instance_mix_preflight[scene] = select_instance_mix_budgets(
                groups, source_by_asset)

    if args.prepare_only:
        preflight = {"status": "geometry_preparation_only_no_image_scoring",
                     "asset_receipt_sha256": sha_bytes(receipt_data),
                     "stock_cut_receipt_sha256": sha_bytes(cuts_data),
                     "python": platform.python_version(), "numpy": np.__version__,
                     "fast_simplification": "0.2.0",
                     "strict_eligible_assets": strict_assets,
                     "strict_eligible_count": len(strict_assets),
                     "time_screen_candidate_assets": time_screen_assets,
                     "time_screen_candidate_count": len(time_screen_assets),
                     "instance_mix_candidate_assets": instance_mix_assets,
                     "instance_mix_candidate_count": len(instance_mix_assets),
                     "instance_mix_budgets": instance_mix_preflight,
                     "selected_screen_assets": screen_assets,
                     "screen_kind": ("instance_mix" if args.instance_mix_screen else
                                     "equal_gpu_time" if args.time_screen else
                                     "strict_exact_geometry"),
                     "assets": source_by_asset}
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(preflight, indent=2, allow_nan=False) + "\n",
                            encoding="utf-8")
        print(f"wrote geometry preflight {args.out}", flush=True)
        return

    minimum_assets = 5
    if len(screen_assets) < minimum_assets:
        preflight = {"status": "quality_not_scored_geometry_gate_not_met",
                     "reason": f"Fewer than {minimum_assets} assets pass the selected geometry eligibility rule",
                     "asset_receipt_sha256": sha_bytes(receipt_data),
                     "stock_cut_receipt_sha256": sha_bytes(cuts_data),
                     "strict_eligible_assets": strict_assets,
                     "strict_eligible_count": len(strict_assets),
                     "time_screen_candidate_assets": time_screen_assets,
                     "time_screen_candidate_count": len(time_screen_assets),
                     "instance_mix_candidate_assets": instance_mix_assets,
                     "instance_mix_candidate_count": len(instance_mix_assets),
                     "instance_mix_budgets": instance_mix_preflight,
                     "selected_screen_assets": screen_assets,
                     "screen_kind": ("instance_mix" if args.instance_mix_screen else
                                     "equal_gpu_time" if args.time_screen else
                                     "strict_exact_geometry"),
                     "assets": source_by_asset}
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(preflight, indent=2, allow_nan=False) + "\n",
                            encoding="utf-8")
        print(f"quality not scored: {len(screen_assets)} selected eligible assets (<{minimum_assets} required)", flush=True)
        return

    adapter = select_adapter("Iris(R) Xe", "D3D12")
    device = adapter.request_device_sync(required_features=["timestamp-query"])
    width, height = 1280, 720
    raster = SceneRaster(device, width, height, BEVY)
    reference = SceneReference(device, 2 * width, 2 * height, 1, False)
    gpu_buffers = {}
    for asset, entry in buffer_cpu.items():
        buffers = {"source": gpu_mesh(device, entry["source"][0], entry["source"][1])}
        for kind in ("qem", "parts"):
            buffers[kind] = gpu_mesh(device, entry[kind][0], entry[kind][1])
        for kind in ("cluster1", "cluster2"):
            buffers[kind] = gpu_mesh(device, None, entry[kind][1], buffers["source"][0])
        gpu_buffers[asset] = buffers

    helpers = [Path(shared.__file__), Path(shared.__file__).with_name("bench_component_gpu.py"),
               Path(shared.__file__).with_name("bench_bevy_smaa.py"),
               Path(shared.__file__).with_name("bench_silhouette_guide_fusion.py"),
               Path(shared.__file__).with_name("bench_sparse_silhouette_guide.py"),
               Path(shared.__file__).with_name("gray_flip.py"), MESHOPT]
    eligibility_level = "cluster1" if args.instance_mix_screen else "cluster2"
    report = {
        "scope": "prospective reconstructed-input local screen; development assets and reused layouts",
        "reference": "original normalized OBJ source rendered at 2x with 4x MSAA, then linear 2x2 resolve",
        "size": [width, height], "reference_size": [2 * width, 2 * height],
        "adapter": dict(adapter.info), "wgpu": wgpu.__version__,
        "python": platform.python_version(), "numpy": np.__version__,
        "fast_simplification": getattr(fast_simplification, "__version__", "0.2.0"),
        "frames_per_batch": args.frames, "batches": args.batches,
        "asset_receipt_sha256": sha_bytes(receipt_data),
        "stock_cut_receipt_sha256": sha_bytes(cuts_data),
        "stock_manifest_sha256_recorded": cuts["manifest_sha256"],
        "scripts": {**{str(path.relative_to(ROOT)): sha_bytes(path.read_bytes()) for path in helpers},
                    str(Path(__file__).relative_to(ROOT)): sha_bytes(Path(__file__).read_bytes())},
        "assets": source_by_asset,
        "screen_kind": ("instance_mix" if args.instance_mix_screen else
                        "equal_gpu_time" if args.time_screen else
                        "strict_exact_geometry"),
        "candidate_eligibility": {
            "selected_assets": screen_assets,
            "strict_exact_face_topology_boundary_assets": strict_assets,
            "time_screen_candidates": time_screen_assets,
            "instance_mix_candidates": instance_mix_assets,
            "instance_mix_budgets": instance_mix_preflight,
            "rule": (f"stock {eligibility_level} must not increase repeated-index, duplicate, degenerate, "
                     "or nonmanifold face/edge counts; boundary-edge count must not increase; "
                     "boundary curve displacement is measured by the captured image metrics"),
        },
        "modes": {name: {"geometry": kind, "reconstruction": reconstruction}
                  for name, kind, reconstruction in screen_settings},
        "limitations": [
            "The face-budget preparation wrapper and rendered-mesh exports are absent; this is a new reconstructed-input screen, not an exact replay.",
            "The source OBJ geometry and stock cluster indices are reused development inputs.",
            "The comparison measures offscreen GPU pass time, not complete frame time, mobile hardware, or user preference.",
            "The equal-GPU-time screen is not a matched-face comparison and does not establish a new geometry method.",
        ],
        "timestamp_retries": [], "scenes": {},
    }
    for scene in shared.SCENES:
        groups, eyes = scene_instances(scene)
        groups = {asset: instances for asset, instances in groups.items() if asset in screen_assets}
        transforms = {asset: device.create_buffer_with_data(data=data, usage=wgpu.BufferUsage.VERTEX)
                      for asset, data in groups.items()}
        plans = {kind: [(*gpu_buffers[asset][kind], transforms[asset], len(group))
                        for asset, group in groups.items()]
                 for kind in ("source", "qem", "parts", "cluster1", "cluster2")}
        mix_transform_buffers = []
        mix_selections = select_instance_mix_budgets(groups, source_by_asset)
        for mix_name, selection in mix_selections.items():
            selected_by_asset = {}
            for item in selection["coarsened_instances"]:
                selected_by_asset.setdefault(item["asset"], set()).add(
                    item["instance_index"])
            mix_draws = []
            for asset, group in groups.items():
                coarse = selected_by_asset.get(asset, set())
                full_indices = [i for i in range(len(group)) if i not in coarse]
                coarse_indices = sorted(coarse)
                if full_indices:
                    full_transforms = (transforms[asset] if len(full_indices) == len(group)
                                       else device.create_buffer_with_data(
                                           data=np.ascontiguousarray(group[full_indices]),
                                           usage=wgpu.BufferUsage.VERTEX))
                    if full_transforms is not transforms[asset]:
                        mix_transform_buffers.append(full_transforms)
                    mix_draws.append((*gpu_buffers[asset]["source"],
                                      full_transforms, len(full_indices)))
                if coarse_indices:
                    coarse_transforms = device.create_buffer_with_data(
                        data=np.ascontiguousarray(group[coarse_indices]),
                        usage=wgpu.BufferUsage.VERTEX)
                    mix_transform_buffers.append(coarse_transforms)
                    mix_draws.append((*gpu_buffers[asset]["cluster1"],
                                      coarse_transforms, len(coarse_indices)))
            plans[mix_name] = mix_draws
        triangle_counts = {kind: sum(draw[2] // 3 * draw[4] for draw in draws)
                           for kind, draws in plans.items()}
        minimum_scene_assets = 4 if args.time_screen else 5
        if triangle_counts["source"] < 1_000_000 or len(groups) < minimum_scene_assets:
            raise ValueError(f"Scene scale contract failed: {scene}")
        row = {"asset_order": list(groups), "instance_transforms": {k: v.tolist() for k, v in groups.items()},
               "triangle_counts": triangle_counts, "indexed_draws": len(groups),
               "lod_mix_selection": mix_selections, "views": []}
        for index, eye in enumerate(eyes[:1] if args.first_view else eyes):
            cap = args.captures / scene / str(index)
            cap.mkdir(parents=True, exist_ok=True)
            if args.instance_mix_screen:
                result = run_view_with_mixes(
                    raster, reference, plans, eye, args.frames, args.batches,
                    f"{scene}/{index}", report["timestamp_retries"], cap,
                    screen_settings)
            else:
                result = run_view(raster, reference, plans, eye, args.frames, args.batches,
                                  f"{scene}/{index}", report["timestamp_retries"], cap, screen_settings)
            row["views"].append(result)
            summary_modes = ("source-msaa4", "qem-msaa4", "meshopt-msaa4",
                             "cluster2-msaa4", "mix10-msaa4", "mix20-msaa4",
                             "mix30-msaa4")
            print(scene, index, triangle_counts,
                  {name: round(float(np.median(result["modes"][name]["gpu_ms"])), 3)
                   for name in summary_modes if name in result["modes"]}, flush=True)
        report["scenes"][scene] = row
        for buffer in transforms.values():
            buffer.destroy()
        for buffer in mix_transform_buffers:
            buffer.destroy()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"wrote {args.out}", flush=True)


if __name__ == "__main__":
    main()
