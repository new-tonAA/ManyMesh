#!/usr/bin/env python3
"""Fit each legal DAG cut independently as an image-quality upper bound."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import tempfile
import time

import numpy as np

try:
    import resource
except ImportError:
    resource = None

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))

from probe_mitsuba_shader_matched_fullmesh_gradient_smoke import (
    LIGHT, scene, sensor, write_colored_triangle_soup)

SIZE = 640
MAX_ITERATIONS = 8
MAX_STEP = 0.002
MAX_DISPLACEMENT = 0.012
SERIALIZED_LIMIT = MAX_DISPLACEMENT - 1e-7
NORMAL_FLOOR = 0.20
TRAIN_IDS = (0, 2, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18, 20, 21, 23)
COUNTS = (2286, 5290, 7934)
SOURCE_SHA = "b23ac1e5f6a8b513dd87bb2d50584676a0098c9e669fb342eaff5c1e2091cc7c"
GEOMETRY_SHA = "3403b80d4868eb483b6c97e0bcef4d30b97332833653be55faead9af3888ecbe"
PRIOR_SHA = "95ab6f518c57e1e7a34aa9c72ba0c16f763b0bb9716b2df6c59446ebecd8e200"
MANIFEST_SHA = "ef6d8cec4ed73372c5f105680fe3a251a29c25c6c10e0fd6bbdd3fb49b3636dd"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def edge_locks(faces, vertex_count):
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
    unique, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    if np.any(counts > 2):
        raise ValueError("Non-manifold edge in frozen geometry")
    boundary = unique[counts == 1]
    locked = np.zeros(vertex_count, dtype=bool)
    if len(boundary):
        locked[np.unique(boundary)] = True
    return locked, int(len(boundary))


def read_arms(geometry_path):
    with np.load(geometry_path, allow_pickle=False) as data:
        global_ids = data["global_ids"]
        union_initial = data["union_initial_positions"].astype(np.float64)
        cuts = []
        for count in COUNTS:
            key = f"cut_{count:05d}"
            union_ids = data[f"cut_{key[4:]}_union_ids"].astype(np.int64)
            global_faces = data[f"cut_{key[4:]}_faces"].astype(np.int64)
            to_local = np.full(len(global_ids), -1, dtype=np.int64)
            to_local[union_ids] = np.arange(len(union_ids))
            faces = to_local[global_faces]
            if np.any(faces < 0) or len(faces) != count:
                raise ValueError(f"DAG cut topology mismatch at {count} faces")
            local_locked = data[f"cut_{key[4:]}_local_locked"].astype(bool)
            if len(local_locked) != len(union_ids):
                raise ValueError("DAG boundary mask does not align with cut vertices")
            cuts.append({"face_count": count, "union_ids": union_ids,
                         "faces": faces, "local_locked": local_locked,
                         "initial_positions": union_initial[union_ids].copy(),
                         "name": f"dag_{count:05d}"})
        controls = []
        for count in COUNTS:
            key = f"cut_{count:05d}"
            positions = data[f"{key}_baseline_positions"].astype(np.float64)
            faces = data[f"{key}_baseline_faces"].astype(np.int64)
            if len(faces) != count:
                raise ValueError(f"Control topology mismatch at {count} faces")
            locked, boundary_edges = edge_locks(faces, len(positions))
            tag = "qem" if count == 7934 else "meshoptimizer"
            controls.append({"face_count": count, "positions": positions,
                             "faces": faces, "locked": locked,
                             "boundary_edges": boundary_edges,
                             "name": f"control_{count:05d}_{tag}"})
    return union_initial, cuts, controls


def make_scene_data(mi, dr, parameter, layouts, gradient):
    """Bind shared or independent positions and recompute exact face emission."""
    scenes = []
    for layout in layouts:
        params = layout["params"]
        local_positions = dr.gather(mi.Point3f,
                                    mi.Point3f(parameter[0::3], parameter[1::3], parameter[2::3]),
                                    mi.UInt(layout["position_ids"].astype(np.uint32)))
        face_ids = layout["faces"].astype(np.uint32)
        p0 = dr.gather(mi.Point3f, local_positions, mi.UInt(face_ids[:, 0]))
        p1 = dr.gather(mi.Point3f, local_positions, mi.UInt(face_ids[:, 1]))
        p2 = dr.gather(mi.Point3f, local_positions, mi.UInt(face_ids[:, 2]))
        normals = dr.normalize(dr.cross(p1 - p0, p2 - p0))
        light = mi.Vector3f(*(float(x) for x in LIGHT))
        values = 0.20 + 0.75 * dr.maximum(dr.dot(normals, light), 0.0)
        colors = dr.repeat(values, 9)
        corner_ids = layout["position_ids"][face_ids.reshape(-1)]
        position_indices = (corner_ids[:, None] * 3 +
                            np.arange(3, dtype=np.uint32)).reshape(-1)
        vertex_positions = dr.gather(mi.Float, parameter, mi.UInt(position_indices))
        params["shape.vertex_positions"] = vertex_positions
        params["shape.vertex_color"] = colors
        params.update()
        scenes.append((layout["scene"], params))
    return scenes


def make_layout(mi, path, positions, faces, position_ids):
    write_colored_triangle_soup(path, positions, faces.astype(np.uint32))
    render_scene = scene(mi, path, {"type": "direct_projective",
                                    "sppp": 1, "sppc": 1, "sppi": 0})
    params = mi.traverse(render_scene)
    params.keep(["shape.vertex_positions", "shape.vertex_color"])
    return {"scene": render_scene, "params": params,
            "faces": faces.astype(np.int64),
            "position_ids": position_ids.astype(np.int64)}


def build_preconditioner(scipy, initial, layouts, locked):
    from scipy.sparse import coo_matrix, diags, eye
    from scipy.sparse.linalg import factorized
    edges = []
    for layout in layouts:
        f = layout["faces"]
        ids = layout["position_ids"]
        local_edges = np.concatenate((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]), axis=0)
        edges.append(ids[local_edges])
    unique_edges = np.unique(np.sort(np.concatenate(edges), axis=1), axis=0)
    a, b = np.concatenate((unique_edges, unique_edges[:, ::-1]), axis=0).T
    adjacency = coo_matrix((np.ones(len(a)), (a, b)),
                           shape=(len(initial), len(initial))).tocsc()
    laplacian = diags(np.asarray(adjacency.sum(axis=1)).ravel()) - adjacency
    free = ~locked
    if not np.any(free):
        raise ValueError("All vertices are locked")
    solver = factorized((eye(len(initial), format="csc") +
                         4 * laplacian)[free, :][:, free].tocsc())
    return free, solver


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--prior-receipt", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--gpu-receipt", type=Path, required=True)
    parser.add_argument("--parity-receipt", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    for path, expected in ((args.source, SOURCE_SHA), (args.geometry, GEOMETRY_SHA),
                           (args.prior_receipt, PRIOR_SHA), (args.manifest, MANIFEST_SHA)):
        if digest(path) != expected:
            raise ValueError(f"Frozen input hash mismatch: {path}")
    protocol_hash = digest(args.protocol)
    parity = json.loads(args.parity_receipt.read_text(encoding="utf-8"))
    gpu = json.loads(args.gpu_receipt.read_text(encoding="utf-8"))
    if parity.get("decision") != "eligible_for_fitting" or not parity.get("pass"):
        raise ValueError("Frozen primal renderer parity gate has not passed")
    if (parity.get("protocol_sha256") != protocol_hash or
            digest(args.gpu_receipt.with_suffix(".npz")) != gpu.get("capture_archive_sha256") or
            digest(args.gpu_receipt) != parity.get("gpu_receipt_sha256")):
        raise ValueError("Parity receipts do not match this frozen run")
    with np.load(args.gpu_receipt.with_suffix(".npz"), allow_pickle=False) as captures:
        target = captures["source"].astype(np.float32)

    import drjit as dr
    import mitsuba as mi
    mi.set_variant("llvm_ad_rgb")
    dr.set_thread_count(2)
    _, cuts, controls = read_arms(args.geometry)
    dag_specs = []
    for cut in cuts:
        layout = dict(cut)
        layout["position_ids"] = np.arange(len(cut["union_ids"]), dtype=np.int64)
        dag_specs.append({
            "name": f"dag_independent_{cut['face_count']:05d}",
            "initial": cut["initial_positions"],
            "layouts": [layout],
            "locked": cut["local_locked"],
        })
    controls_layout_specs = []
    for control in controls:
        control["position_ids"] = np.arange(len(control["positions"]), dtype=np.int64)
        controls_layout_specs.append(control)

    pattern_path = ROOT / "tools/mmtrain/CPU_MSAA_SURROGATE_SAMPLE_POSITIONS_20261127.json"
    pattern = json.loads(pattern_path.read_text(encoding="utf-8"))
    offsets = {(row["axis"], row["sample_index"]): row["subpixel_coordinate_px"]
               for row in pattern["rows"]}
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    views = {int(row["view_id"]): np.asarray(row["basis"], dtype=np.float64)
             for row in manifest["views"]}
    cameras = {}
    for view_id in TRAIN_IDS:
        for sample in range(4):
            sx, sy = offsets[("x", sample)], offsets[("y", sample)]
            cameras[(view_id, sample)] = sensor(
                mi, views[view_id], SIZE, SIZE,
                (sx - 0.5) / SIZE, (sy - 0.5) / SIZE)
    targets = {view_id: mi.TensorXf(np.repeat(
        target[view_id].astype(np.float32)[..., None], 3, axis=2))
        for view_id in TRAIN_IDS}

    args.work.mkdir(parents=True, exist_ok=True)
    all_specs = list(dag_specs)
    all_specs.extend({"name": control["name"], "initial": control["positions"],
                      "layouts": [control], "locked": control["locked"]}
                     for control in controls)
    results = {}
    total_started = time.perf_counter()
    for spec in all_specs:
        name = spec["name"]
        initial = np.asarray(spec["initial"], dtype=np.float64)
        layouts = []
        for index, layout_spec in enumerate(spec["layouts"]):
            faces = layout_spec["faces"]
            ids = layout_spec["position_ids"]
            path = args.work / f"{name}_{index}.ply"
            layouts.append(make_layout(mi, path, initial[ids].astype(np.float32),
                                       faces, ids))
        locked = spec["locked"]
        free, solve = build_preconditioner(None, initial, layouts, locked)
        initial_normals = []
        for layout in layouts:
            f, ids = layout["faces"], layout["position_ids"]
            points = initial[ids]
            normal = np.cross(points[f[:, 1]] - points[f[:, 0]],
                              points[f[:, 2]] - points[f[:, 0]])
            norm_sq = np.einsum("ij,ij->i", normal, normal)
            if np.any(norm_sq <= 1e-20):
                raise ValueError(f"Degenerate initial face in {name}")
            initial_normals.append((normal, norm_sq))

        def evaluate(points, with_gradient):
            parameter = mi.Float(points.astype(np.float32).ravel())
            if with_gradient:
                dr.enable_grad(parameter)
            bound_scenes = make_scene_data(mi, dr, parameter, layouts, with_gradient)
            total = None
            count = 0
            for scene_obj, params in bound_scenes:
                for view_id in TRAIN_IDS:
                    for sample in range(4):
                        image = mi.render(scene_obj, params=params,
                                          sensor=cameras[(view_id, sample)],
                                          seed=20261127 + 4 * view_id + sample)
                        term = dr.mean(dr.square(image - targets[view_id]))
                        total = term if total is None else total + term
                        count += 1
            total = total / count
            value = float(np.asarray(total.numpy()).item())
            if not with_gradient:
                return value, None
            dr.backward(total)
            gradient = np.asarray(dr.grad(parameter).numpy(), dtype=np.float64).reshape(points.shape)
            if not np.all(np.isfinite(gradient)):
                raise ValueError(f"Non-finite gradient in {name}")
            return value, gradient

        current = initial.copy()
        start_loss, _ = evaluate(current, False)
        history = []
        for iteration in range(MAX_ITERATIONS):
            before, gradient = evaluate(current, True)
            update = np.zeros_like(current)
            update[free] = -solve(gradient[free])
            update[locked] = 0.0
            longest = float(np.linalg.norm(update, axis=1).max())
            row = {"iteration": iteration, "loss_before": before,
                   "loss_after": before, "preconditioned_step_max": longest,
                   "accepted": False, "rejected_trials": []}
            history.append(row)
            if not np.isfinite(longest) or longest <= 1e-20:
                row["stop_reason"] = "zero_or_nonfinite_gradient"
                break
            update *= MAX_STEP / longest
            accepted = False
            for backtrack in range(9):
                delta = current - initial + update * (0.5 ** backtrack)
                length = np.linalg.norm(delta, axis=1)
                over = length > SERIALIZED_LIMIT
                if np.any(over):
                    delta[over] *= (SERIALIZED_LIMIT / length[over])[:, None]
                proposal = initial + delta
                proposal[locked] = initial[locked]
                normal_values = []
                valid = True
                for layout, (reference_normals, reference_sq) in zip(
                        layouts, initial_normals, strict=True):
                    f, ids = layout["faces"], layout["position_ids"]
                    points = proposal[ids]
                    n = np.cross(points[f[:, 1]] - points[f[:, 0]],
                                 points[f[:, 2]] - points[f[:, 0]])
                    ratio = np.einsum("ij,ij->i", reference_normals, n) / reference_sq
                    minimum = float(ratio.min())
                    normal_values.append(minimum)
                    if not np.all(np.isfinite(n)) or minimum < NORMAL_FLOOR:
                        valid = False
                maximum_displacement = float(np.linalg.norm(proposal - initial, axis=1).max())
                if not valid or maximum_displacement > MAX_DISPLACEMENT + 1e-10:
                    row["rejected_trials"].append({"backtrack": backtrack,
                        "reason": "topology_geometry_constraint", "min_normal_ratio": normal_values,
                        "max_displacement": maximum_displacement})
                    continue
                after, _ = evaluate(proposal, False)
                if after < before - 1e-12:
                    current = proposal
                    row.update(loss_after=after, accepted=True,
                               backtrack=backtrack, min_normal_ratio=normal_values,
                               max_displacement=maximum_displacement)
                    accepted = True
                    break
                row["rejected_trials"].append({"backtrack": backtrack,
                                               "reason": "no_training_loss_decrease",
                                               "loss": after})
            if not accepted:
                row["stop_reason"] = "line_search_exhausted"
                break
            print(json.dumps({"arm": name, "iteration": iteration,
                              "accepted": row["accepted"],
                              "loss_before": row["loss_before"],
                              "loss_after": row["loss_after"],
                              "backtrack": row.get("backtrack")}), flush=True)
        stored = current.astype(np.float32).astype(np.float64)
        stored_delta = stored - initial.astype(np.float32).astype(np.float64)
        stored_length = np.linalg.norm(stored_delta, axis=1)
        over = stored_length > SERIALIZED_LIMIT
        if np.any(over):
            stored_delta[over] *= (SERIALIZED_LIMIT / stored_length[over])[:, None]
            stored = (initial.astype(np.float32).astype(np.float64) + stored_delta).astype(np.float32).astype(np.float64)
        stored[locked] = initial[locked].astype(np.float32).astype(np.float64)
        max_displacement = float(np.linalg.norm(
            stored - initial.astype(np.float32).astype(np.float64), axis=1).max())
        normals_min = []
        for layout, (reference_normals, reference_sq) in zip(layouts, initial_normals, strict=True):
            f, ids = layout["faces"], layout["position_ids"]
            points = stored[ids]
            n = np.cross(points[f[:, 1]] - points[f[:, 0]],
                         points[f[:, 2]] - points[f[:, 0]])
            ratios = np.einsum("ij,ij->i", reference_normals, n) / reference_sq
            normals_min.append(float(ratios.min()))
        boundary_unchanged = bool(np.array_equal(stored[locked],
                                                  initial.astype(np.float32).astype(np.float64)[locked]))
        structural = (boundary_unchanged and max_displacement <= MAX_DISPLACEMENT and
                      all(value >= NORMAL_FLOOR for value in normals_min))
        results[name] = {"positions": stored.astype(np.float32),
                         "start_loss": start_loss,
                         "end_loss": evaluate(stored, False)[0],
                         "accepted_steps": sum(bool(r["accepted"]) for r in history),
                         "history": history,
                         "structural": {"pass": structural,
                             "locked_vertices": int(locked.sum()),
                             "locked_vertices_unchanged": boundary_unchanged,
                             "max_displacement": max_displacement,
                             "displacement_limit": MAX_DISPLACEMENT,
                             "min_signed_normal_ratio_by_layout": normals_min,
                             "normal_floor": NORMAL_FLOOR,
                             "face_counts": [int(len(layout["faces"])) for layout in layouts]}}
        print(json.dumps({"arm": name, "accepted_steps": results[name]["accepted_steps"],
                          "train_loss_start": start_loss, "train_loss_end": results[name]["end_loss"],
                          "structural_pass": structural}), flush=True)

    archive_data = {
        f"{spec['name']}_positions": results[spec["name"]]["positions"]
        for spec in dag_specs
    }
    for control in controls:
        archive_data[f"{control['name']}_positions"] = results[control["name"]]["positions"]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    archive_path = args.out.with_suffix(".npz")
    np.savez_compressed(archive_path, **archive_data)
    receipt = {
        "status": "cpu_independent_dag_cuts_and_controls_fit_complete",
        "source_sha256": digest(args.source), "geometry_sha256": digest(args.geometry),
        "prior_receipt_sha256": digest(args.prior_receipt),
        "manifest_sha256": digest(args.manifest), "protocol_sha256": protocol_hash,
        "gpu_receipt_sha256": digest(args.gpu_receipt),
        "parity_receipt_sha256": digest(args.parity_receipt),
        "runner_sha256": digest(Path(__file__)),
        "archive_sha256": digest(archive_path), "archive_bytes": archive_path.stat().st_size,
        "backend": "Mitsuba llvm_ad_rgb direct_projective with dynamic flat-face primary emission",
        "training_views": list(TRAIN_IDS), "training_resolution": [SIZE, SIZE],
        "reference_source": "D3D12 original source at 1280x1280 4x MSAA, 2x2 linear box resolve to 640x640",
        "sample_offsets_sha256": digest(pattern_path), "iterations_max": MAX_ITERATIONS,
        "maximum_step": MAX_STEP, "maximum_displacement": MAX_DISPLACEMENT,
        "normal_floor": NORMAL_FLOOR,
        "purpose": "independent per-cut quality upper bound; not a shared-DAG result",
        "cut_boundary_masks": "frozen local_locked mask from the legal geometry archive",
        "arms": {name: {key: value for key, value in result.items() if key != "positions"}
                 for name, result in results.items()},
        "package_versions": {name: importlib.metadata.version(name) for name in
                              ("mitsuba", "drjit", "numpy", "scipy", "scikit-image")},
        "platform": platform.platform(),
        "peak_rss_bytes": (int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024)
                           if resource is not None else None),
        "elapsed_seconds": time.perf_counter() - total_started,
        "limits": ["one reused development asset", "not asset-held-out confirmation",
                   "CPU training objective; final quality requires new Iris Xe captures",
                   "no mobile or human-preference evidence"],
    }
    args.out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "archive_bytes": receipt["archive_bytes"],
                      "elapsed_seconds": receipt["elapsed_seconds"],
                      "all_structural_pass": all(item["structural"]["pass"]
                                                  for item in results.values())}), flush=True)


if __name__ == "__main__":
    main()
