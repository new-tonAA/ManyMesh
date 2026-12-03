#!/usr/bin/env python3
"""Apply an index-only reorder to a renderer PLY without changing geometry."""

import argparse
import json
from pathlib import Path

import numpy as np

from recompute_ply_normals import write_with_normals
from bench_quality_curve_gpu import load_ply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("indices", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    vertices, original = load_ply(args.input)
    payload = json.loads(args.indices.read_text(encoding="utf-8"))
    reordered = np.asarray(payload["indices"], dtype=np.uint32)
    remap = np.asarray(payload["remap"], dtype=np.uint32)
    if len(reordered) != len(original) or len(reordered) % 3:
        raise ValueError("reordered index count does not match the input triangle list")
    used = np.unique(np.asarray(original, dtype=np.uint32))
    if len(remap) <= int(used.max()) or np.any(remap[used] >= len(used)):
        raise ValueError("invalid vertex-fetch remap")
    order = np.argsort(remap[used], kind="stable")
    mapped = remap[used][order]
    if not np.array_equal(mapped, np.arange(len(used), dtype=np.uint32)):
        raise ValueError("vertex-fetch remap is not compact")
    reordered_vertices = np.asarray(vertices)[used[order]]
    if reordered.size and int(reordered.max()) >= len(reordered_vertices):
        raise ValueError("reordered index references an absent vertex")
    write_with_normals(args.output, reordered_vertices, reordered)
    print({"faces": int(len(reordered) // 3), "vertices": int(len(reordered_vertices)),
           "geometry": "positions and triangle set unchanged"})


if __name__ == "__main__":
    main()
