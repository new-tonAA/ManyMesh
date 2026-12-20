"""Portable replay input registry for the provoking-index measurements."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from audit_ply_boundary_contract import read_ply, welded_ids

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GPU = HERE/"bench_component_gpu.py"
PARENTS = HERE/"nested_gpu_raw_20261220.json"
SOURCE_LIST = HERE/"sliding_provoking_raw_20261220.json"


def digest(path):
    data = path.read_bytes()
    # The capture host wrote one compact JSON line with CRLF. Restore
    # its terminator only for comparisons to the historical digests.
    if path.parent == HERE and path.name.endswith("_raw_20261220.json"):
        data = data.removesuffix(b"\r\n").removesuffix(b"\n")+b"\r\n"
    elif path.suffix in (".py", ".md") and path.parent == HERE:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compact(path):
    vertices, faces = read_ply(path)
    ids = welded_ids(vertices).reshape(-1)
    _, first = np.unique(ids, return_index=True)
    used, inverse = np.unique(ids[faces].reshape(-1), return_inverse=True)
    return vertices[first[used]], inverse.reshape(-1, 3)


def inputs(directory):
    require(digest(SOURCE_LIST) == "7f08546a755977b7b726d41516d2da32f528e669b67b6574ef7d57bde53bf967",
            "source registry changed")
    files = directory/"locations.json"
    locations = json.loads(files.read_text()) if files.exists() else {}
    assets = {}
    for r in json.loads(SOURCE_LIST.read_text())["rows"]:
        i, arm = r["name"].split("-")
        paths = assets.setdefault(i, {})
        for label, key in (("source", r["source"]), (arm, r["parent"])):
            p = ROOT/locations[key] if key in locations else directory/(key+".ply")
            require(digest(p) == key, f"wrong PLY {p}")
            paths[label] = p
    yield from assets.items()


def verify_indices(raw):
    # Timing fields vary between calls to the upstream library.
    arrays = {k: {o: {n: entry[o][n] for n in ("faces", "index", "remap")}
                  for o in ("input", "cache")} for k, entry in raw.items()}
    payload = json.dumps(arrays, sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(payload).hexdigest() ==
            "9c8393b408848de44d7436ff23218b8e9ed17979cfbb4baa8ac300a1765ccd38",
            "upstream arrays changed")


def packed_flat(vertices, faces, center, scale):
    triangles = vertices[faces]
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    if np.any(lengths <= 1e-18):
        raise ValueError("degenerate triangle in render input")
    normals /= lengths[:, None]
    positions = ((triangles - center) * scale).astype(np.float32).reshape(-1, 3)
    repeated_normals = np.repeat(normals.astype(np.float32), 3, axis=0)
    packed = np.ascontiguousarray(np.column_stack((positions, repeated_normals)), dtype=np.float32)
    indices = np.arange(len(packed), dtype=np.uint32)
    return packed, indices


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    data = {i+"-"+name: compact(paths[name])[1].tolist()
            for i, paths in inputs(args.folder) for name in ("manymesh", "control")}
    with (args.folder/"inputs.json").open("x", encoding="utf-8") as out:
        json.dump(data, out, separators=(",", ":"))


if __name__ == "__main__":
    main()
