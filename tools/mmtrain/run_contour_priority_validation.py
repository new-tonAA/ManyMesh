"""Run the frozen 18-asset contour-priority QEM validation screen."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
import scipy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/mmgeo"))
sys.path.insert(0, str(ROOT / "tools/mmtrain"))

from audit_cut_boundary_geometry import normalize, source_frame
from audit_target_budget_visibility import load_obj
from bench_contour_importance_qem import (
    ContourPriorityQEM,
    compare_images,
    contour_importance,
)
from bench_upstream_clusterlod import compact
from preflight_appearance_meshes import audit, boundary
import progressive_geometry_baseline
from progressive_geometry_baseline import ProgressiveQEM


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def geometry_digest(geometry):
    positions, triangles = geometry
    hasher = hashlib.sha256()
    hasher.update(np.ascontiguousarray(positions, dtype=np.float64).tobytes())
    hasher.update(np.ascontiguousarray(triangles, dtype=np.int64).tobytes())
    return hasher.hexdigest()


def package_version(name):
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "unavailable"


def run_asset(asset, manifest, out_dir, script_sha):
    name = asset["asset"]
    output = out_dir / f"{name}.json"
    source_path = ROOT / asset["source_relative_path"]
    if digest(source_path) != asset["source_sha256"]:
        raise ValueError(f"{name}: source hash differs from frozen manifest")
    if output.exists():
        prior = json.loads(output.read_text(encoding="utf-8"))
        if (prior.get("source_sha256") == asset["source_sha256"]
                and prior.get("runner_sha256") == script_sha
                and prior.get("manifest_sha256") == digest(MANIFEST_PATH)):
            print(f"resume: verified existing receipt for {name}", flush=True)
            return prior
        raise ValueError(f"{name}: existing receipt does not match frozen run")

    raw, raw_faces = load_obj(source_path)
    if len(raw_faces) != asset["source_faces"]:
        raise ValueError(f"{name}: parsed source face count differs from manifest")
    center, radius = source_frame(raw)
    normalized = normalize(raw, center, radius)
    points, remap = np.unique(normalized, axis=0, return_inverse=True)
    faces = remap[raw_faces]
    target = asset["target_faces"]
    source = compact(points, faces)
    reference_edges = boundary(*source)

    start = time.perf_counter()
    importance = contour_importance(points, faces, count=64)
    precompute_seconds = time.perf_counter() - start
    result = {
        "schema": 1,
        "asset": name,
        "class": asset["class"],
        "uncertainty_group": asset["uncertainty_group"],
        "license": asset["license"],
        "source_relative_path": asset["source_relative_path"],
        "source_sha256": asset["source_sha256"],
        "source_faces": len(faces),
        "target_faces": target,
        "manifest_sha256": digest(MANIFEST_PATH),
        "runner_sha256": script_sha,
        "contour_method_sha256": digest(Path(__file__).with_name(
            "bench_contour_importance_qem.py")),
        "qem_implementation_sha256": digest(Path(progressive_geometry_baseline.__file__)),
        "precompute_seconds": precompute_seconds,
        "fitting_views": 64,
        "lambda": 1,
        "nonzero_importance_vertices": int(np.count_nonzero(importance)),
        "arms": {},
        "views": [],
    }
    geometries = {}
    for arm, solver_type in (("qem", ProgressiveQEM),
                             ("contour_priority", ContourPriorityQEM)):
        start = time.perf_counter()
        solver = (solver_type(points, faces) if arm == "qem"
                  else solver_type(points, faces, importance))
        solver.advance(target)
        geometry = compact(solver.p, solver.f[solver.alive])
        eligibility = audit(reference_edges, *geometry)
        eligibility["elapsed_seconds"] = time.perf_counter() - start
        eligibility["collapses"] = len(solver.actions)
        eligibility["geometry_sha256"] = geometry_digest(geometry)
        result["arms"][arm] = eligibility
        geometries[arm] = geometry

    eligible = all(
        row["faces"] == target and row["topology_error"] is None
        and row["boundary_preserved"] for row in result["arms"].values())
    result["eligible"] = eligible
    if eligible:
        result["views"] = compare_images(source, geometries)
        if len(result["views"]) != 24:
            raise ValueError(f"{name}: renderer returned an unexpected view count")
    else:
        result["exclusion_reason"] = "exact-face, topology, or directed-boundary gate failed"

    result["environment"] = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "flip_evaluator": package_version("flip-evaluator"),
        "scikit_image": package_version("scikit-image"),
    }
    output.write_text(json.dumps(result, indent=2) + "\n",
                      encoding="utf-8", newline="\n")
    print(f"{name}: eligible={eligible} faces={target} views={len(result['views'])}",
          flush=True)
    return result


def main():
    global MANIFEST_PATH
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    MANIFEST_PATH = args.manifest.resolve()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if (manifest.get("status") != "frozen before contour-priority validation scoring"
            or len(manifest.get("assets", [])) != 18):
        raise ValueError("The expected frozen 18-asset manifest is required")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    script_sha = digest(Path(__file__))
    for asset in manifest["assets"]:
        run_asset(asset, manifest, args.out_dir, script_sha)


if __name__ == "__main__":
    MANIFEST_PATH = Path(__file__).resolve()
    main()
