"""Deterministic bidirectional quadrature against continuous triangles."""
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pack_endpoint_refinement as pack
from pack_endpoint_refinement import base, require, sha256

SPEC = base.HERE / "ENDPOINT_SURFACE_PROTOCOL_20261221.md"
PRIOR = base.OUT / "endpoint-bucket-20261221.json"
RESULT = base.OUT / "endpoint-surface-20261221.json"


def dot(a, b):
    return np.einsum("ij,ij->i", a, b)


def squared(p, t):
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    n = np.cross(b-a, c-a)
    best = np.full(len(t), np.inf)
    inside = np.ones(len(t), dtype=bool)
    for x, y in ((a, b), (b, c), (c, a)):
        e = y-x
        u = p-x
        inside &= dot(np.cross(e, u), n) >= 0
        v = u - np.clip(dot(u, e)/dot(e, e), 0, 1)[:, None]*e
        best = np.minimum(best, dot(v, v))
    return np.where(inside, dot(p-a, n)**2/dot(n, n), best)


def box_error(p, low, high):
    delta = np.maximum(0, np.maximum(low-p, p-high))
    return dot(delta, delta)


class Surface:
    def __init__(self, faces, pos):
        self.faces = sorted(faces)
        self.tri = pos[np.asarray(self.faces)]
        a, b, c = self.tri.transpose(1, 0, 2)
        n = np.cross(b-a, c-a)
        self.area = np.linalg.norm(n, axis=1)
        self.normals = n/self.area[:, None]
        centers = self.tri.mean(axis=1)
        # Pad to a perfect binary tree with duplicate leaves.
        count = 1 << (len(faces)-1).bit_length()
        ids = np.arange(count)[None, :] % len(faces)
        while ids.shape[1] > 1:
            pts = centers[ids]
            axis = np.ptp(pts, axis=1).argmax(axis=1)
            vals = np.take_along_axis(pts, axis[:, None, None], axis=2)[:, :, 0]
            ids = np.take_along_axis(ids, np.argsort(vals, axis=1, kind="stable"), axis=1)
            ids = ids.reshape(len(ids)*2, -1)
        self.ids = ids.ravel()
        low = self.tri[self.ids].min(axis=1)
        high = self.tri[self.ids].max(axis=1)
        self.boxes = []
        while len(low) > 1:
            self.boxes.append((low, high))
            low = np.minimum(low[::2], low[1::2])
            high = np.maximum(high[::2], high[1::2])
        self.boxes.reverse()

    def closest(self, points):
        # Descend once to seed each query with a feasible distance.
        nodes = np.zeros(len(points), dtype=np.int64)
        for low, high in self.boxes:
            left = nodes*2
            dl = box_error(points, low[left], high[left])
            dr = box_error(points, low[left+1], high[left+1])
            nodes = left+(dr < dl)
        upper = squared(points, self.tri[self.ids[nodes]])
        nodes.fill(0)
        query = np.arange(len(points))
        for low, high in self.boxes:
            nodes = (2*nodes[:, None]+[0, 1]).ravel()
            query = np.repeat(query, 2)
            keep = box_error(points[query], low[nodes], high[nodes]) <= upper[query]+1e-14
            query, nodes = query[keep], nodes[keep]
        faces = self.ids[nodes]
        d2 = squared(points[query], self.tri[faces])
        best = np.full(len(points), np.inf)
        np.minimum.at(best, query, d2)
        nearest = np.full(len(points), len(self.faces))
        match = d2 == best[query]
        np.minimum.at(nearest, query[match], faces[match])
        require(np.all(best <= upper+1e-14) and np.all(nearest < len(self.faces)), "pruning")
        for i in np.linspace(0, len(points)-1, 4, dtype=int):
            brute = squared(points[i], self.tri)
            require(nearest[i] == np.argmin(brute) and np.isclose(best[i], brute.min(),
                    atol=1e-18, rtol=1e-12), "exhaustive check")
        return np.sqrt(best), nearest


def directed(source, target):
    shared = set(target.faces)
    ids = np.array([i for i, f in enumerate(source.faces) if f not in shared], dtype=int)
    weights = source.area[ids]/source.area.sum()
    bary = np.eye(3)*0.5+1/6
    points = (bary @ source.tri[ids]).reshape(-1, 3)
    dist, index = target.closest(points)
    normals = np.abs(dot(np.repeat(source.normals[ids], 3, axis=0), target.normals[index]))
    return dict(changed=len(ids), fraction=float(weights.sum()),
                distance=float(weights @ dist.reshape(-1, 3).mean(axis=1)),
                normal=float(1-weights @ (1-normals.reshape(-1, 3).mean(axis=1))))


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    tri = np.array([[[0., 0, 0], [1., 0, 0], [0., 1, 0]]]*3)
    points = np.array([[.2, .2, 2.], [.4, -1., 0], [-2., -1., 0]])
    require(np.allclose(squared(points, tri), [4, 1, 5]), "point cases")
    prior = json.loads(PRIOR.read_text())
    require(prior["script"] == sha256(base.HERE/"complete_endpoint_oracle.py"), "oracle script")
    packed = json.loads(pack.RESULT.read_text())
    require(packed["binary"] == sha256(pack.BINARY) and
            packed["script"] == sha256(Path(pack.__file__)), "packing")
    _, pos, rim, levels = pack.fan.get_levels()
    coarse, source, events, _ = pack.decode(pack.BINARY.read_bytes())
    require(coarse == levels[16] and source == levels[0], "endpoint")
    full = Surface(source, pos)
    results = {}
    for stage, (i, j) in enumerate(zip(packed["path"], packed["path"][1:])):
        if j == i+1:
            continue
        k = (i+j)//2
        choices = prior["results"][str(k)]["choices"]
        group = [(a, b) for s, a, b in events if s == stage]
        results[k] = {}
        for name in ("stock", "xyz", "additive", "exact"):
            mesh = levels[k] if name == "stock" else levels[i].copy()
            if name != "stock":
                for n in choices[name]:
                    a, b = group[n]
                    require(mesh.issuperset(a) and mesh.isdisjoint(b), "mix")
                    mesh.difference_update(a)
                    mesh.update(b)
            require(len(mesh) == len(levels[k]) and base.audit(sorted(mesh), pos) == rim, "budget")
            cut = Surface(mesh, pos)
            a, b = directed(full, cut), directed(cut, full)
            row = dict(forward=a, reverse=b, distance=(a["distance"]+b["distance"])/2,
                       normal=(a["normal"]+b["normal"])/2)
            results[k][name] = row
            print(k, name, row["distance"], row["normal"], flush=True)
    base.save(RESULT, dict(results=results, prior=sha256(PRIOR), binary=sha256(pack.BINARY),
                           script=sha256(Path(__file__)), protocol=sha256(SPEC)), start)


if __name__ == "__main__":
    main()
