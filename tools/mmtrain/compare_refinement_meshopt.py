"""Compare the frozen fine-context control to the pinned position-only simplifier."""
import json
from math import log10
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter

import numpy as np
import psutil
import scipy
import skimage
from skimage.metrics import structural_similarity

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import probe_refinement_shade as sh
from probe_refinement_support import require, sha256, PIXELS
from solve_refinement_zero_error import topology
from gray_flip import gray_flip
from cluster_decoder_surface_quality import surface_metrics

FOLDER = sh.s.direct.ROOT / "out"
PROTOCOL = HERE / "REFINEMENT_MESHOPT_PROTOCOL_20261221.md"
OUT = FOLDER / "refinement-meshopt-20261221.json"
DIAGONALS = FOLDER / "refinement-diagonals-20261221.json"
BUDGET = FOLDER / "refinement-shade-budget-20261221.json"


def simplify(points, faces, report):
    upstream = FOLDER / "research-baselines/meshoptimizer-v1.3"
    helper = HERE / "meshopt_v13_position_batch.mjs"
    module = upstream / "js/meshopt_simplifier.js"
    spec = PROTOCOL.read_text()
    git = ["git", "-c", "core.autocrlf=true", "-c", "core.filemode=false", "-C", str(upstream)]
    revision = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    require(revision in spec and not subprocess.check_output(git + ["status", "--porcelain"]),
            "upstream revision")
    require(sha256(helper) in spec and sha256(module) in spec, "helper or module")
    report.update(revision=revision, helper=sha256(helper), module=sha256(module),
                  node=subprocess.check_output(["node", "--version"], text=True).strip())
    with tempfile.TemporaryDirectory(dir=FOLDER) as folder:
        request, response = Path(folder)/"in.json", Path(folder)/"out.json"
        request.write_text(json.dumps([dict(positions=np.asarray(points).ravel().tolist(),
                                             indices=np.asarray(faces).ravel().tolist(),
                                             targetTriangles=7872)]))
        start = perf_counter()
        subprocess.run(["node", helper, module, request, response], check=True, timeout=120)
        report["nodeSeconds"] = perf_counter()-start
        report["simplifier"] = json.loads(response.read_text())[0]
    indices = np.array(report["simplifier"]["indices"]).reshape(-1, 3)
    require(indices.min() >= 0 and indices.max() < len(points), "indices")
    return indices


def measure(xyz, box, faces):
    x0, y0, x1, y1 = box
    proj = [((x-x0)*(48/(x1-x0)), (y1-y)*(48/(y1-y0))) for x, y, z in xyz]
    pixels = sh.raster(faces, xyz, proj, box)
    return np.array([pixels.get(j, sh.EMPTY)[1] for j in range(4*PIXELS)]).reshape(48, 48, 4)


def main():
    start = perf_counter()
    require(not OUT.exists(), "create-only receipt")
    old = json.loads(DIAGONALS.read_text())
    require(sha256(BUDGET) == old["budget"] and sha256(Path(sh.__file__)) == old["raster"],
            "replay inputs")
    doc, rows, nodes, roots, children, paths, hits, _, hashes, _, pos, faces = sh.s.load_case()
    require(hashes == old["inputs"], "input hashes")
    report = dict(inputs=hashes, metadata=sh.s.metadata(), diagonals=sha256(DIAGONALS),
                  protocol=sha256(PROTOCOL), script=sha256(Path(__file__)),
                  versions=[np.__version__, scipy.__version__, skimage.__version__],
                  helpers={name: sha256(Path(sys.modules[name].__file__)) for name in
                           ("gray_flip", "cluster_decoder_surface_quality", "solve_refinement_zero_error")})
    cut = json.loads(BUDGET.read_text())["arms"]["fine"]["cut"]
    candidate = np.concatenate([nodes[n]["indices"] for n in cut]).reshape(-1, 3)
    control = simplify(pos[:doc["sourceVertices"]], faces, report)
    arms = dict(fine=candidate, meshopt=control)
    source, boundary = topology(faces, pos)
    report["topology"] = dict(source=source)
    eligible = True
    for name, tris in arms.items():
        stats, border = topology(tris, pos)
        stats["boundaryDifference"] = len(border ^ boundary)
        report["topology"][name] = stats
        eligible &= len(tris) == 7872 and not any(stats[k] for k in
            ("duplicate", "degenerate", "nonManifold", "orientation", "boundaryDifference"))
    print(report["topology"], flush=True)
    report["eligible"] = eligible
    if eligible:
        report["surface"] = {k: surface_metrics((pos, faces), (pos, t), 20000, 20261221)
                             for k, t in arms.items()}
        records = []
        for row in old["views"]:
            view = np.array(row["signs"])/np.sqrt(3)
            right = np.cross([0, 0, 1], view)
            right /= np.linalg.norm(right)
            xyz = (np.asarray(pos) @ np.stack([right, np.cross(view, right), view]).T).tolist()
            ref = measure(xyz, row["bounds"], faces)
            record = dict(signs=row["signs"])
            for name, tris in arms.items():
                image = measure(xyz, row["bounds"], tris.tolist())
                a, b = ref.mean(2), image.mean(2)
                loss = int(np.sum((ref.sum(2)-image.sum(2))**2))
                record[name] = dict(sse=loss, psnr=10*log10(1020**2*PIXELS/loss),
                                    ssim=structural_similarity(a, b, data_range=255.),
                                    grayFlip=gray_flip(a, b, 67.),
                                    xor=int(np.count_nonzero((ref > 0) != (image > 0))))
            require(record["fine"]["sse"] == row["loss"]["fine"], "replay mismatch")
            records.append(record)
        report["views"] = records
        for name in arms:
            loss = sum(row[name]["sse"] for row in records)
            report[name] = dict(sse=loss, psnr=10*log10(1020**2*PIXELS*len(records)/loss),
                                ssim=float(np.mean([row[name]["ssim"] for row in records])),
                                grayFlip=float(np.mean([row[name]["grayFlip"] for row in records])),
                                xor=sum(row[name]["xor"] for row in records))
            print(name, report[name], report["surface"][name])
    report.update(seconds=perf_counter()-start, peakPythonBytes=psutil.Process().memory_info().peak_wset)
    with OUT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)


if __name__ == "__main__":
    main()
