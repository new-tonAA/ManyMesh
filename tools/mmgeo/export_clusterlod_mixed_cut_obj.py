#!/usr/bin/env python3
"""Export a disjoint ClusterLOD group frontier as a triangle OBJ.

This is a research-only exporter. It accepts group ids from a hierarchy whose
refinement links have already passed ``audit_clusterlod_partition_graph.py``;
it does not infer boundary compatibility for an arbitrary graph.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def export(hierarchy_path: Path, groups: list[int], output: Path) -> dict:
    payload = json.loads(hierarchy_path.read_text(encoding="utf-8"))
    all_groups = payload["groups"]
    if len(groups) != len(set(groups)):
        raise ValueError("duplicate selected group")
    if any(group < 0 or group >= len(all_groups) for group in groups):
        raise ValueError("selected group outside hierarchy")

    selected_faces: list[tuple[int, int, int]] = []
    selected_triangles = 0
    for group_id in groups:
        group = all_groups[group_id]
        start = int(group["clusterOffset"])
        stop = start + int(group["clusterCount"])
        for cluster in payload["clusters"][start:stop]:
            indices = [int(index) for index in cluster["indices"]]
            if len(indices) % 3:
                raise ValueError(f"cluster {group_id} has non-triangle indices")
            selected_triangles += len(indices) // 3
            selected_faces.extend(tuple(indices[index:index + 3])
                    for index in range(0, len(indices), 3))

    vertex_count = len(payload["vertices"])
    if any(index < 0 or index >= vertex_count for face in selected_faces for index in face):
        raise ValueError("selected face references a vertex outside the source table")
    if selected_triangles != len(selected_faces):
        raise AssertionError("triangle accounting mismatch")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="ascii", newline="\n") as stream:
        for vertex in payload["vertices"]:
            stream.write("v " + " ".join(f"{float(value):.9g}" for value in vertex[:3]) + "\n")
        for a, b, c in selected_faces:
            stream.write(f"f {a + 1} {b + 1} {c + 1}\n")

    return {
        "hierarchy": str(hierarchy_path.resolve()),
        "hierarchy_sha256": sha256(hierarchy_path),
        "groups": groups,
        "triangles": selected_triangles,
        "vertices": vertex_count,
        "obj": str(output.resolve()),
        "obj_sha256": sha256(output),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hierarchy", type=Path)
    parser.add_argument("--groups", required=True,
            help="comma-separated group ids forming one disjoint frontier")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    groups = [int(value) for value in args.groups.split(",") if value]
    print(json.dumps(export(args.hierarchy, groups, args.out), indent=2))


if __name__ == "__main__":
    main()
