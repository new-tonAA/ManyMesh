#!/usr/bin/env python3
"""Enumerate disjoint ClusterLOD frontiers and reject bad topology early."""

from __future__ import annotations

import argparse
import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path


def topology(payload: dict, group_ids: list[int]) -> dict:
    vertices = payload["vertices"]
    faces = []
    for group_id in group_ids:
        group = payload["groups"][group_id]
        start = int(group["clusterOffset"])
        stop = start + int(group["clusterCount"])
        for cluster in payload["clusters"][start:stop]:
            indices = [int(index) for index in cluster["indices"]]
            faces.extend((indices[i], indices[i + 1], indices[i + 2])
                    for i in range(0, len(indices), 3))

    point = lambda index: tuple(round(float(value), 6) for value in vertices[index][:3])
    face_keys = Counter(tuple(sorted(point(index) for index in face)) for face in faces)
    edges = Counter()
    degenerate = 0
    for a, b, c in faces:
        pa, pb, pc = point(a), point(b), point(c)
        if pa == pb or pb == pc or pc == pa:
            degenerate += 1
        for left, right in ((pa, pb), (pb, pc), (pc, pa)):
            edges[tuple(sorted((left, right)))] += 1
    return {
        "triangles": len(faces),
        "duplicate_faces": sum(count - 1 for count in face_keys.values() if count > 1),
        "degenerate_triangles": degenerate,
        "nonmanifold_edges": sum(count > 2 for count in edges.values()),
        "boundary_edges": sum(count == 1 for count in edges.values()),
    }


def chains(payload: dict) -> list[list[int]]:
    by_parent = defaultdict(list)
    for group_id, group in enumerate(payload["groups"]):
        start = int(group["clusterOffset"])
        stop = start + int(group["clusterCount"])
        parents = sorted({int(cluster["refined"]) for cluster in payload["clusters"][start:stop]
                if int(cluster["refined"]) >= 0})
        if len(parents) > 1:
            raise ValueError(f"group {group_id} has multiple refined parents: {parents}")
        by_parent[parents[0] if parents else None].append(group_id)

    roots = by_parent[None]
    result = []
    for root in roots:
        chain = [root]
        while True:
            children = by_parent.get(chain[-1], [])
            if not children:
                break
            if len(children) != 1:
                raise ValueError(f"parent {chain[-1]} has {len(children)} children")
            chain.append(children[0])
        result.append(chain)
    return result


def enumerate_frontiers(path: Path, target: int | None) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    root_chains = chains(payload)
    rows = []
    for selected in itertools.product(*root_chains):
        selected = list(selected)
        row = topology(payload, selected)
        row["groups"] = selected
        row["valid_topology"] = all(row[key] == 0 for key in
                ("duplicate_faces", "degenerate_triangles", "nonmanifold_edges"))
        row["target_delta"] = row["triangles"] - target if target is not None else None
        rows.append(row)
    rows.sort(key=lambda row: (not row["valid_topology"],
            abs(row["target_delta"]) if target is not None else row["triangles"], row["triangles"]))
    return {
        "hierarchy": str(path.resolve()),
        "root_chains": root_chains,
        "frontier_count": len(rows),
        "valid_topology_count": sum(row["valid_topology"] for row in rows),
        "target": target,
        "frontiers": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hierarchy", type=Path)
    parser.add_argument("--target", type=int)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = enumerate_frontiers(args.hierarchy, args.target)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in
            ("root_chains", "frontier_count", "valid_topology_count", "target")}, indent=2))


if __name__ == "__main__":
    main()
