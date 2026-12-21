"""Compare a frozen external witness with the certified forest lower bound."""
import json
from math import log10
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare_refinement_meshopt as cmp
from probe_refinement_support import require, sha256, PIXELS

PROTOCOL = HERE / "REFINEMENT_FOREST_LIMIT_PROTOCOL_20261221.md"
OUT = cmp.FOLDER / "refinement-forest-limit-20261221.json"
AUDIT = cmp.FOLDER / "refinement-shade-price-audit-20261221.json"
CERT = cmp.FOLDER / "refinement-shade-completion-20261221.json"


def main():
    start = perf_counter()
    require(not OUT.exists(), "create-only receipt")
    witness = json.loads(cmp.OUT.read_text())
    audit = json.loads(AUDIT.read_text())
    require(sha256(cmp.OUT) in PROTOCOL.read_text() and witness["eligible"], "witness")
    require(audit["certificate"] == sha256(CERT) and
            json.loads(CERT.read_text())["oracle"] == sha256(cmp.BUDGET), "certificate")
    budget = json.loads(cmp.BUDGET.read_text())
    joint = budget["arms"]["joint"]
    require(audit["lower"] == audit["upper"] == joint["total"], "optimality")
    doc, rows, nodes, roots, children, paths, hits, _, hashes, bounds, pos, faces = cmp.sh.s.load_case()
    require(hashes == budget["inputs"] == witness["inputs"], "inputs")
    arms = dict(joint=np.concatenate([nodes[n]["indices"] for n in joint["cut"]]).reshape(-1, 3),
                meshopt=np.asarray(witness["simplifier"]["indices"]).reshape(-1, 3))
    report = dict(inputs=hashes, control=sha256(cmp.OUT), audit=sha256(AUDIT),
                  script=sha256(Path(__file__)), protocol=sha256(PROTOCOL), helper=sha256(Path(cmp.__file__)),
                  lower=audit["lower"], views=[], surface={}, topology={})
    _, border = cmp.topology(faces, pos)
    for name, tris in arms.items():
        stats, boundary = cmp.topology(tris, pos)
        require(len(tris) == 7872 and boundary == border and not any(
            stats[k] for k in ("duplicate", "degenerate", "nonManifold", "orientation")), name)
        report["topology"][name] = stats
        report["surface"][name] = cmp.surface_metrics((pos, faces), (pos, tris), 20000, 20261221)
    for i, box in enumerate(bounds):
        ref = cmp.measure(pos, box, faces)
        row = dict(view=["XY", "YZ", "ZX"][i])
        for name, tris in arms.items():
            image = cmp.measure(pos, box, tris.tolist())
            a, b = ref.mean(2), image.mean(2)
            loss = int(np.sum((ref.sum(2)-image.sum(2))**2))
            row[name] = dict(sse=loss, psnr=10*log10(1020**2*PIXELS/loss),
                             ssim=cmp.structural_similarity(a, b, data_range=255.),
                             grayFlip=cmp.gray_flip(a, b, 67.),
                             xor=int(np.count_nonzero((ref > 0) != (image > 0))))
        require(row["joint"]["sse"] == joint["perView"][i], "fit replay")
        report["views"].append(row)
        pos = [(y, z, x) for x, y, z in pos]
    for name in arms:
        metrics = [row[name] for row in report["views"]]
        total = sum(r["sse"] for r in metrics)
        report[name] = dict(sse=total, psnr=10*log10(1020**2*PIXELS*3/total),
                            ssim=sum(r["ssim"] for r in metrics)/3,
                            grayFlip=sum(r["grayFlip"] for r in metrics)/3,
                            xor=sum(r["xor"] for r in metrics))
    report.update(excluded=report["meshopt"]["sse"] < audit["lower"],
                  seconds=perf_counter()-start, peakBytes=psutil.Process().memory_info().peak_wset)
    print(report["joint"], report["meshopt"], report["excluded"])
    with OUT.open("x") as stream:
        json.dump(report, stream, allow_nan=False, indent=2)


if __name__ == "__main__":
    main()
