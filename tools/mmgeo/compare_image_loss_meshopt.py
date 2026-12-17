#!/usr/bin/env python3
"""Matched-face, matched-view geometry-proxy comparison for the 24-edit replay."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


ROOT = Path(__file__).resolve().parents[2]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read_obj(path):
    positions, triangles = [], []
    for line in path.read_text(encoding="utf8").splitlines():
        fields = line.split()
        if fields and fields[0] == "v":
            positions.append([float(value) for value in fields[1:4]])
        elif fields and fields[0] == "f":
            triangles.append([int(value.split("/")[0]) - 1 for value in fields[1:4]])
    return np.asarray(positions, dtype=np.float64), np.asarray(triangles, dtype=np.int64)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    pilot = load_module("depth_reference", ROOT / "tools/mmgeo/depth_candidate_pilot.py")
    helper = ROOT / "tools/mmtrain/meshopt_simplify.cjs"
    result = {
        "scope": "same source, per-view exact face count; geometry-only filtered coverage+depth SSE, 128px, 3x raster, Gaussian sigma .9; not color/perceptual quality",
        "meshoptimizer_helper": str(helper.relative_to(ROOT)),
        "assets": {},
    }
    for asset, target in (("monkey", 15696), ("pirate", 4962)):
        source, faces, _ = pilot.load_capture(
            ROOT / "out/filter-real-candidates" / f"{asset}.json")
        frames = []
        for frame in range(6):
            angle = float(np.linspace(2.13, 2.48, 6)[frame])
            transform = pilot.camera(source, angle, 128)
            projected = pilot.project(source, transform)
            full, _ = pilot.raster(projected, faces, np.ones(len(faces), bool),
                                   (0, 0, 128, 128), 3)
            reference = pilot.filtered(full, .9, 3)
            methods = {}
            for policy in ("corner", "cumulative"):
                path = ROOT / "out/image-loss-depth-24" / f"{asset}-{frame}-{policy}.obj"
                positions, triangles = read_obj(path)
                image, _ = pilot.raster(pilot.project(positions, transform), triangles,
                                        np.ones(len(triangles), bool), (0, 0, 128, 128), 3)
                methods[policy] = {
                    "faces": int(len(triangles)),
                    "sse": pilot.metrics(pilot.filtered(image, .9, 3) - reference)["total"],
                }
            with tempfile.TemporaryDirectory(prefix="mm-image-meshopt-") as folder:
                source_json, output_json = Path(folder) / "input.json", Path(folder) / "output.json"
                source_json.write_text(json.dumps({
                    "positions": projected.tolist(), "triangles": faces.tolist(),
                    "targetTriangles": target, "targetError": 1e6,
                }), encoding="utf8")
                completed = subprocess.run(
                    [args.node, str(helper), str(source_json), str(output_json)],
                    capture_output=True, text=True, timeout=180, check=False)
                if completed.returncode:
                    raise RuntimeError(completed.stderr[-1200:])
                raw = json.loads(output_json.read_text(encoding="utf8"))
            indices = np.asarray(raw["indices"], dtype=np.int64)
            used, inverse = np.unique(indices, return_inverse=True)
            meshopt_positions, meshopt_faces = projected[used], inverse.reshape(-1, 3)
            image, _ = pilot.raster(meshopt_positions, meshopt_faces,
                                    np.ones(len(meshopt_faces), bool),
                                    (0, 0, 128, 128), 3)
            methods["meshoptimizer"] = {
                "faces": int(len(meshopt_faces)),
                "sse": pilot.metrics(pilot.filtered(image, .9, 3) - reference)["total"],
                "requested_faces": target,
                "reported_error": raw.get("error"),
            }
            counts = [methods[key]["faces"] for key in
                      ("corner", "cumulative", "meshoptimizer")]
            frames.append({"frame": frame, "angle": angle,
                           "equal_budget": len(set(counts)) == 1, "methods": methods})
        result["assets"][asset] = {"requested_faces": target, "frames": frames}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
