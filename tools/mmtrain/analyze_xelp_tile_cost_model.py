"""Score the frozen Xe-LP screen-cell GPU-time prediction preflight."""

import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.optimize import lsq_linear

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmtrain"))
DEPS = [ROOT / "out/image-quality-deps", ROOT / "out/geometry-refinement-pilot/deps"]
for path in DEPS:
    if path.exists():
        sys.path.insert(0, str(path))
import fast_simplification
import bench_equal_budget_reconstructed_inputs as prep

CAPTURE_PATH = ROOT / "tools/mmtrain/equal_gpu_time_instance_mix_capture_20261128.json"
BASELINE_PATH = ROOT / "out/mixed-scene/baseline-720p.json"
PREFLIGHT_PATH = ROOT / "out/equal-gpu-reconstructed-20261128/instance-mix-preflight.json"
OUT_PATH = ROOT / "out/xelp-tile-cost-model-20261128/result.json"
WIDTH, HEIGHT = 1280, 720
FOV_Y = math.radians(40.0)
MODES = ["source-msaa4", "qem-msaa4", "meshopt-msaa4", "cluster1-msaa4",
         "cluster2-msaa4", "mix10-msaa4", "mix20-msaa4", "mix30-msaa4"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def projection(eye):
    eye = np.asarray(eye, dtype=np.float64)
    forward = -eye / np.linalg.norm(eye)
    right = np.cross(forward, np.array((0.0, 1.0, 0.0)))
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    camera = np.eye(4, dtype=np.float64)
    camera[:3, :3] = np.stack((right, up, forward))
    camera[:3, 3] = -camera[:3, :3] @ eye
    focal = 1.0 / math.tan(FOV_Y / 2.0)
    near, far = 0.05, 25.0
    proj = np.array(((focal * HEIGHT / WIDTH, 0, 0, 0),
                     (0, focal, 0, 0),
                     (0, 0, far / (far - near), -far * near),
                     (0, 0, 1, 0)), dtype=np.float64)
    return proj @ camera


def projected_features(vertices, faces, transform, eye, cell_sizes):
    """Return projected area and clipped triangle-AABB cell fan-out proxies."""
    p = np.asarray(vertices, dtype=np.float64)
    tx, ty, tz, scale, cs, sn = map(float, transform)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    world = np.column_stack((tx + scale * (cs * x + sn * z),
                             ty + scale * y,
                             tz + scale * (cs * z - sn * x),
                             np.ones(len(p))))
    clip = (projection(eye) @ world.T).T
    w = clip[:, 3]
    tri_w = w[np.asarray(faces, dtype=np.int64)]
    if np.any(tri_w <= 0):
        raise ValueError("triangle crosses/has nonpositive clip w; frozen proxy is undefined")
    ndc = clip[:, :2] / w[:, None]
    screen = np.column_stack(((ndc[:, 0] * 0.5 + 0.5) * WIDTH,
                              (0.5 - ndc[:, 1] * 0.5) * HEIGHT))
    tri = screen[np.asarray(faces, dtype=np.int64)]
    x0, x1 = tri[:, :, 0].min(axis=1), tri[:, :, 0].max(axis=1)
    y0, y1 = tri[:, :, 1].min(axis=1), tri[:, :, 1].max(axis=1)
    area = 0.5 * np.abs((tri[:, 1, 0] - tri[:, 0, 0]) * (tri[:, 2, 1] - tri[:, 0, 1])
                        - (tri[:, 1, 1] - tri[:, 0, 1]) * (tri[:, 2, 0] - tri[:, 0, 0]))
    visible = (x1 >= 0) & (y1 >= 0) & (x0 < WIDTH) & (y0 < HEIGHT)
    area_sum = float(area[visible].sum())
    fans = {}
    for size in cell_sizes:
        ix0 = np.floor(np.maximum(x0, 0) / size).astype(np.int64)
        iy0 = np.floor(np.maximum(y0, 0) / size).astype(np.int64)
        ix1 = np.floor(np.minimum(x1, WIDTH - 1e-9) / size).astype(np.int64)
        iy1 = np.floor(np.minimum(y1, HEIGHT - 1e-9) / size).astype(np.int64)
        fans[size] = int(((ix1 - ix0 + 1) * (iy1 - iy0 + 1))[visible].sum())
    return area_sum, fans


def load_assets(capture, preflight):
    stock_manifest = json.loads((ROOT / "out/mixed-scene/stock/cluster-cuts.json").read_text())
    manifest_sha = sha((ROOT / "out/mixed-scene/stock/cluster-cuts.json").read_bytes())
    if manifest_sha != capture["stock_cut_receipt_sha256"]:
        raise ValueError(f"stock cut receipt hash mismatch: {manifest_sha}")
    assets = {}
    checks = []
    names = sorted({a for scene in capture["scenes"].values() for a in scene["asset_order"]})
    for name in names:
        source = ROOT / "out/mixed-scene/stock" / name / "input.obj"
        raw = source.read_bytes()
        receipt = preflight["assets"][name]
        if sha(raw) != receipt["input_obj_sha256"]:
            raise ValueError(f"source OBJ hash mismatch: {name}")
        positions, normals, faces = prep.load_obj(source)
        source_vertices = np.asarray(positions, np.float32)
        cuts = stock_manifest["assets"][name]["cuts"]
        geoms = {"source": (source_vertices, faces.astype(np.int64))}
        for depth in (1, 2):
            kind = f"cluster{depth}"
            path = ROOT / "out/mixed-scene/stock" / name / f"cluster-depth{depth}.npy"
            indices = np.load(path, allow_pickle=False)
            if sha(path.read_bytes()) != cuts[kind]["sha256"]:
                raise ValueError(f"cluster hash mismatch: {name}/{kind}")
            geoms[kind] = (source_vertices, indices.reshape(-1, 3).astype(np.int64))
        target = int(cuts["cluster2"]["count"])
        qpos, qfaces = fast_simplification.simplify(
            positions, faces.astype(np.int32), target_count=target, preserve_border=False)
        _, qindices = prep.compact_mesh(qpos, qfaces)
        mflat, _attempts = prep.meshopt_indices(positions, faces, target, ROOT / "out")
        # The rendering preflight compacts vertices but retains the same geometric positions.
        qverts = np.asarray(qpos, dtype=np.float32)
        # fast_simplification returns a compacted/remapped mesh with no unused vertices.
        used_q, inverse_q = np.unique(qfaces.reshape(-1), return_inverse=True)
        qverts = qpos[used_q]
        qfaces = inverse_q.reshape(-1, 3)
        used_m, inverse_m = np.unique(mflat.reshape(-1), return_inverse=True)
        mverts = positions[used_m]
        mfaces = inverse_m.reshape(-1, 3)
        geoms["qem"] = (qverts, qfaces)
        geoms["meshopt"] = (mverts, mfaces)
        expected = {"source": receipt["source_face_count"],
                    "cluster1": receipt["cluster1_face_count"],
                    "cluster2": receipt["cluster2_face_count"],
                    "qem": receipt["qem_face_count"],
                    "meshopt": receipt["meshopt_face_count"]}
        actual = {k: len(v[1]) for k, v in geoms.items()}
        checks.append({"asset": name, "obj_sha256": sha(raw), "expected_faces": expected,
                       "actual_faces": actual, "exact": expected == actual})
        assets[name] = geoms
    return assets, checks


def add_mesh_feature(row, geom, transform, eye, cell_sizes):
    verts, faces = geom
    area, fan = projected_features(verts, faces, transform, eye, cell_sizes)
    row["triangles"] += len(faces)
    row["unique_vertices"] += int(len(np.unique(faces)))
    row["area"] += area
    for size in cell_sizes:
        row[f"fan{size}"] += fan[size]


def build_observations(capture, baseline, assets, checks):
    if not all(c["exact"] for c in checks):
        bad = [c for c in checks if not c["exact"]]
        raise ValueError(f"reconstructed geometry counts mismatch: {bad}")
    rows = []
    for scene_name, scene in capture["scenes"].items():
        base_scene = baseline["scenes"][scene_name]
        if scene["asset_order"] != [a for a in base_scene["asset_order"] if a in scene["asset_order"]]:
            raise ValueError(f"asset order mismatch: {scene_name}")
        transforms = base_scene["instance_transforms"]
        for vi, view in enumerate(scene["views"]):
            base_view = base_scene["views"][vi]
            eye = base_view["eye"]
            feat_by_asset_mode = {}
            for asset in scene["asset_order"]:
                for geom_name in ("source", "qem", "meshopt", "cluster1", "cluster2"):
                    features = []
                    for transform in transforms[asset]:
                        f = {"triangles": 0, "unique_vertices": 0, "area": 0.0,
                             "fan8": 0, "fan16": 0, "fan32": 0}
                        add_mesh_feature(f, assets[asset][geom_name], transform, eye, (8, 16, 32))
                        features.append(f)
                    feat_by_asset_mode[(asset, geom_name)] = features
            for mode in MODES:
                measured = view["modes"].get(mode)
                if measured is None:
                    raise ValueError(f"missing timing mode {scene_name}/{vi}/{mode}")
                samples = measured["gpu_ms"]
                if len(samples) != 72:
                    raise ValueError(f"expected 72 GPU samples: {scene_name}/{vi}/{mode}: {len(samples)}")
                geometry = {"source-msaa4": "source", "qem-msaa4": "qem",
                            "meshopt-msaa4": "meshopt", "cluster1-msaa4": "cluster1",
                            "cluster2-msaa4": "cluster2"}.get(mode)
                selected = {}
                if mode.startswith("mix"):
                    mix_key = mode.split("-")[0]
                    selected = {(it["asset"], int(it["instance_index"]))
                                for it in scene["lod_mix_selection"][mix_key]["coarsened_instances"]}
                f = {"draws": 0, "triangles": 0, "unique_vertices": 0, "area": 0.0,
                     "fan8": 0, "fan16": 0, "fan32": 0}
                for asset in scene["asset_order"]:
                    per_asset = feat_by_asset_mode
                    if geometry is not None:
                        for inst, values in enumerate(per_asset[(asset, geometry)]):
                            f["draws"] += int(inst == 0)
                            for key in ("triangles", "unique_vertices", "area", "fan8", "fan16", "fan32"):
                                f[key] += values[key]
                    else:
                        chosen_indices = {j for aa, j in selected if aa == asset}
                        split = bool(chosen_indices and len(chosen_indices) < len(transforms[asset]))
                        # Each geometry batch per asset is one indexed draw.
                        f["draws"] += 1 + int(split)
                        for inst, values in enumerate(per_asset[(asset, "source")]):
                            geom_name = "cluster1" if (asset, inst) in selected else "source"
                            values = per_asset[(asset, geom_name)][inst]
                            for key in ("triangles", "unique_vertices", "area", "fan8", "fan16", "fan32"):
                                f[key] += values[key]
                rows.append({"layout": scene_name, "view": vi, "mode": mode,
                             "target_gpu_ms": float(np.median(samples)), **f})
    return rows


def fit_eval(rows, features):
    folds, predictions = [], []
    coefficients = []
    y = np.asarray([r["target_gpu_ms"] for r in rows])
    layouts = sorted({r["layout"] for r in rows})
    for held in layouts:
        test = np.array([r["layout"] == held for r in rows])
        train = ~test
        x = np.asarray([[r[k] for k in features] for r in rows], dtype=np.float64)
        means = x[train].mean(axis=0)
        scales = x[train].std(axis=0)
        scales[scales == 0] = 1
        z = (x - means) / scales
        design = np.column_stack((np.ones(len(rows)), z))
        bounds = (np.r_[[-np.inf], np.zeros(len(features))], np.full(len(features) + 1, np.inf))
        model = lsq_linear(design[train], y[train], bounds=bounds, method="trf", tol=1e-12)
        coefficients.append({"held_out_layout": held,
                             "standardized_slopes": {k: float(v) for k, v in zip(features, model.x[1:])},
                             "intercept_ms_at_training_means": float(model.x[0])})
        pred = design[test] @ model.x
        idx = np.flatnonzero(test)
        err = np.abs(pred - y[test])
        rel = err / np.maximum(y[test], 1e-9)
        folds.append({"held_out_layout": held, "n": int(test.sum()),
                      "mae_ms": float(err.mean()), "relative_mae": float(err.mean() / y[test].mean()),
                      "median_ape": float(np.median(rel)), "worst_relative_error": float(rel.max())})
        for i, p in zip(idx, pred):
            predictions.append({"row": int(i), "prediction_ms": float(p)})
    predictions.sort(key=lambda item: item["row"])
    errors = np.asarray([p["prediction_ms"] for p in predictions]) - y
    abs_err = np.abs(errors)
    relative = abs_err / y
    return {"features": features, "folds": folds, "pooled_n": len(rows),
            "pooled_mae_ms": float(abs_err.mean()),
            "pooled_relative_mae": float(abs_err.mean() / y.mean()),
            "pooled_median_ape": float(np.median(relative)),
            "pooled_worst_relative_error": float(relative.max()),
            "fold_coefficients": coefficients,
            "feature_ranges": {k: [float(min(r[k] for r in rows)), float(max(r[k] for r in rows))]
                               for k in features},
            "predictions": predictions}


def main():
    capture = json.loads(CAPTURE_PATH.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    baseline_hash = sha(BASELINE_PATH.read_bytes())
    raw_capture_path = ROOT / "out/equal-gpu-reconstructed-20261128/instance-mix-result.json"
    raw_capture_hash = sha(raw_capture_path.read_bytes())
    if baseline_hash != capture["asset_receipt_sha256"]:
        raise ValueError("baseline/source asset receipt hash mismatch")
    if raw_capture_hash != capture["source_raw_capture_sha256"]:
        raise ValueError("raw capture hash mismatch")
    stock_cut_path = ROOT / "out/mixed-scene/stock/cluster-cuts.json"
    stock_cut_receipt = json.loads(stock_cut_path.read_text(encoding="utf-8"))
    if capture["stock_manifest_sha256_recorded"] != stock_cut_receipt["manifest_sha256"]:
        raise ValueError("recorded embedded stock manifest hash mismatch")
    if sha(stock_cut_path.read_bytes()) != capture["stock_cut_receipt_sha256"]:
        raise ValueError("stock cut receipt file hash mismatch")
    if preflight["asset_receipt_sha256"] != capture["asset_receipt_sha256"]:
        raise ValueError("preflight asset receipt hash mismatch")
    if preflight["stock_cut_receipt_sha256"] != capture["stock_cut_receipt_sha256"]:
        raise ValueError("preflight stock cut receipt hash mismatch")
    script_checks = []
    for script_name, expected_hash in capture["scripts"].items():
        path = ROOT / script_name.replace("\\", "/")
        actual_hash = sha(path.read_bytes())
        script_checks.append({"path": script_name, "expected_sha256": expected_hash,
                              "actual_sha256": actual_hash, "exact": actual_hash == expected_hash})
    if not all(item["exact"] for item in script_checks):
        raise ValueError("one or more captured renderer/preparation scripts changed")
    assets, checks = load_assets(capture, preflight)
    rows = build_observations(capture, baseline, assets, checks)
    models = {
        "H1_draw_plus_triangles": ["draws", "triangles"],
        "H4_style_draw_vertices_projected_area": ["draws", "unique_vertices", "area"],
        "H4_plus_8px_fanout": ["draws", "unique_vertices", "area", "fan8"],
        "H4_plus_16px_fanout_primary": ["draws", "unique_vertices", "area", "fan16"],
        "H4_plus_32px_fanout": ["draws", "unique_vertices", "area", "fan32"],
    }
    scores = {name: fit_eval(rows, features) for name, features in models.items()}
    base = scores["H4_style_draw_vertices_projected_area"]
    candidate = scores["H4_plus_16px_fanout_primary"]
    improvement = 1 - candidate["pooled_relative_mae"] / base["pooled_relative_mae"]
    fold_improvements = [1 - c["relative_mae"] / b["relative_mae"]
                         for b, c in zip(base["folds"], candidate["folds"])]
    passed = improvement >= 0.10 and sum(x >= 0 for x in fold_improvements) >= 2
    report = {
        "status": "pass_screen" if passed else "closed_for_current_dataset",
        "protocol": "tools/mmtrain/XELP_TILE_COST_MODEL_PREFLIGHT_20261128_PROTOCOL.md",
        "input_hashes": {"capture": sha(CAPTURE_PATH.read_bytes()),
                         "baseline": baseline_hash,
                         "raw_capture": raw_capture_hash,
                         "preflight": sha(PREFLIGHT_PATH.read_bytes()),
                         "stock_cut_manifest_file": sha(stock_cut_path.read_bytes()),
                         "stock_manifest_embedded": stock_cut_receipt["manifest_sha256"]},
        "adapter": capture["adapter"], "geometry_reconstruction_checks": checks,
        "captured_script_hash_checks": script_checks,
        "observation_count": len(rows), "layout_count": len({r["layout"] for r in rows}),
        "samples_per_timing_row": 72,
        "scores": scores,
        "observations": rows,
        "primary_decision": {"baseline": "H4_style_draw_vertices_projected_area",
                             "candidate": "H4_plus_16px_fanout_primary",
                             "relative_mae_improvement": improvement,
                             "fold_improvements": dict(zip([f["held_out_layout"] for f in base["folds"]], fold_improvements)),
                             "threshold_relative_mae_improvement": 0.10,
                             "pass": passed},
        "limitations": ["all layouts reuse the same nine development assets",
                        "16px cells are a screen-space AABB fan-out proxy, not physical tile dimensions or a hardware counter",
                        "flat-shader offscreen GPU pass only; no full frame, mobile, power, quality, or controller result",
                        "repeated timestamp samples are collapsed to medians and are not independent scenes"]
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "rows": len(rows),
                      "geometry_counts_exact": all(c["exact"] for c in checks),
                      "models": {k: {"relative_mae": v["pooled_relative_mae"],
                                     "median_ape": v["pooled_median_ape"],
                                     "folds": [f["relative_mae"] for f in v["folds"]]}
                                 for k, v in scores.items()},
                      "primary_decision": report["primary_decision"],
                      "receipt": str(OUT_PATH)}, indent=2))


if __name__ == "__main__":
    main()
