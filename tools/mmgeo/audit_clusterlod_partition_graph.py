#!/usr/bin/env python3
"""Audit ClusterLOD refinement groups for spatial mixed-cut eligibility.

The upstream exporter records a refined-group id per cluster.  This helper
summarizes each group and reports overlapping child-group sets at a depth.  An
overlap is a warning that the stock links are not an independent region cover;
it is not a license to assemble a mixed cut without boundary reconstruction.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def audit(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    groups = payload["groups"]
    clusters = payload["clusters"]
    rows = []
    by_depth = defaultdict(list)
    for group_id, group in enumerate(groups):
        start = int(group["clusterOffset"])
        stop = start + int(group["clusterCount"])
        members = clusters[start:stop]
        refined = sorted({int(cluster["refined"]) for cluster in members if int(cluster["refined"]) >= 0})
        triangles = sum(int(cluster["triangles"]) for cluster in members)
        row = {
            "group": group_id,
            "depth": int(group["depth"]),
            "clusters": len(members),
            "triangles": triangles,
            "refined_groups": refined,
        }
        rows.append(row)
        by_depth[row["depth"]].append(row)

    overlaps = []
    for depth, depth_rows in sorted(by_depth.items()):
        for index, left in enumerate(depth_rows):
            left_set = set(left["refined_groups"])
            if not left_set:
                continue
            for right in depth_rows[index + 1:]:
                shared = sorted(left_set.intersection(right["refined_groups"]))
                if shared:
                    overlaps.append({
                        "depth": depth,
                        "left_group": left["group"],
                        "right_group": right["group"],
                        "shared_refined_groups": shared,
                    })

    return {
        "hierarchy": str(path.resolve()),
        "source_vertices": len(payload.get("vertices", [])),
        "group_count": len(groups),
        "groups": rows,
        "overlapping_refinement_pairs": overlaps,
        "independent_mixed_cut_links": not overlaps,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hierarchy", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = audit(args.hierarchy)
    encoded = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(encoded, encoding="utf-8")
    print(encoded, end="")


if __name__ == "__main__":
    main()
