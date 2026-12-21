"""Replay the four frozen exact-face cuts on oblique camera directions."""
from itertools import product
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_refinement_shade as sh
from probe_refinement_support import require, sha256, PIXELS

BUDGET = sh.s.direct.ROOT / "out/refinement-shade-budget-20261221.json"
OUT = sh.s.direct.ROOT / "out/refinement-diagonals-20261221.json"
PROTOCOL = sh.s.HERE / "REFINEMENT_VIEW_TRANSFER_PROTOCOL_20261221.md"


def main():
    start = perf_counter()
    require(not OUT.exists(), "create-only receipt")
    require(sha256(BUDGET) in PROTOCOL.read_text(), "wrong budget receipt")
    data = json.loads(BUDGET.read_text())
    doc, rows, nodes, roots, children, paths, hits, _, hashes, bounds, pos, faces = sh.s.load_case()
    require(hashes == data["inputs"], "wrong inputs")
    cuts = {name: row["cut"] for name, row in data["arms"].items()}
    require(all(sum(rows[n]["tri"] for n in cut) == 7872 for cut in cuts.values()), "budget")
    needed = set(doc["leaves"]).union(*cuts.values())
    triangles = {n: np.asarray(nodes[n]["indices"]).reshape(-1, 3).tolist() for n in needed}
    scores = []
    for signs in product((-1, 1), repeat=3):
        view = np.array(signs)/np.sqrt(3)
        right = np.cross([0, 0, 1], view)
        right /= np.linalg.norm(right)
        rotation = np.stack([right, np.cross(view, right), view])
        rotated = np.asarray(pos) @ rotation.T
        x0, y0 = rotated[:, :2].min(0)
        x1, y1 = rotated[:, :2].max(0)
        dx, dy = .04*(x1-x0), .04*(y1-y0)
        box = tuple(map(float, (x0-dx, y0-dy, x1+dx, y1+dy)))
        x0, y0, x1, y1 = box
        xyz = rotated.tolist()
        proj = [((x-x0)*(48/(x1-x0)), (y1-y)*(48/(y1-y0))) for x, y, z in xyz]
        maps = {n: sh.raster(tris, xyz, proj, box) for n, tris in triangles.items()}

        def gray(keys):
            return [keys.get(j, sh.EMPTY)[1] for j in range(4*PIXELS)]

        def compose(cut):
            front = {}
            for n in cut:
                for j, key in maps[n].items():
                    front[j] = max(front.get(j, sh.EMPTY), key)
            return gray(front)

        ref = gray(sh.raster(faces, xyz, proj, box))
        require(compose(doc["leaves"]) == ref, "leaf parity")
        loss = {}
        for name, cut in cuts.items():
            image = compose(cut)
            loss[name] = sum((sum(image[j:j+4])-sum(ref[j:j+4]))**2 for j in range(0, len(ref), 4))
        scores.append(dict(signs=signs, bounds=box, loss=loss))
        print(signs, loss, flush=True)
    totals = {k: sum(v["loss"][k] for v in scores) for k in cuts}
    report = dict(totals=totals, views=scores, inputs=hashes, budget=sha256(BUDGET),
                  protocol=sha256(PROTOCOL), script=sha256(Path(__file__)),
                  raster=sha256(Path(sh.__file__)), numpy=np.__version__, metadata=sh.s.metadata(),
                  seconds=perf_counter()-start, peakBytes=psutil.Process().memory_info().peak_wset)
    print(totals)
    with OUT.open("x") as stream:
        json.dump(report, stream, indent=2)


if __name__ == "__main__":
    main()
