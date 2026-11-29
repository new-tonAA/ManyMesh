#!/usr/bin/env python3
"""Prepare matched-cut same-child parent variants from audited ManyMesh graphs."""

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


def verified_graph(record: dict) -> dict:
    path = Path(record["path"])
    if sha256(path) != record["sha256"]:
        raise ValueError(f"graph hash mismatch: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def child_regions(graph: dict, parent_id: int) -> tuple[tuple[int, ...], ...]:
    nodes = {int(node["id"]): node for node in graph["dag"]}
    cache: dict[int, tuple[int, ...]] = {}

    def leaves(node_id: int) -> tuple[int, ...]:
        if node_id not in cache:
            children = list(map(int, nodes[node_id]["children"]))
            cache[node_id] = ((node_id,) if not children else
                              tuple(sorted(leaf for child in children for leaf in leaves(child))))
        return cache[node_id]

    return tuple(sorted(tuple(sorted(leaves(int(child))))
                        for child in nodes[parent_id]["children"]))


def make_variant(base: dict, native_graph: dict, native_group: int,
                 replacement_graph: dict | None, replacement: tuple[int, int, int] | None) -> dict:
    native_nodes = {int(node["id"]): node for node in native_graph["dag"]}
    replacement_nodes = ({int(node["id"]): node for node in replacement_graph["dag"]}
                         if replacement_graph else {})
    chosen = []
    replaced = False
    for native_id in map(int, native_graph["selectedNodes"]):
        source_group, node_id = native_group, native_id
        if replacement and native_id == replacement[0]:
            source_group, node_id = replacement[2], replacement[1]
            replaced = True
        node = (native_nodes if source_group == native_group else replacement_nodes)[node_id]
        chosen.append({"group": source_group, "node": node_id,
                       "triangles": int(node["tri"]), "material": int(node["material"]),
                       "submesh": int(node["submesh"])})
    if replacement and not replaced:
        raise ValueError(f"source parent {replacement[0]} is absent from native selectedNodes")
    triangle_count = sum(row["triangles"] for row in chosen)
    return {
        "status": "prepared_for_geometry_audit",
        "asset": base["asset"],
        "groups": sorted({row["group"] for row in chosen}),
        "chosen": chosen,
        "triangleCount": triangle_count,
        "triangleBudget": triangle_count,
        "inputs": base["inputs"],
        "variant": {"nativeGroup": native_group,
                    "replacement": (None if replacement is None else {
                        "sourceNode": replacement[0], "alternativeNode": replacement[1],
                        "alternativeGroup": replacement[2]})},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_cut", type=Path)
    parser.add_argument("--native-group", type=int, default=2)
    parser.add_argument("--alternative-group", type=int, default=8)
    parser.add_argument("--source-node", type=int, default=1622)
    parser.add_argument("--alternative-node", type=int, default=1597)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    base = json.loads(args.base_cut.read_text(encoding="utf-8"))
    records = {int(row["group"]): row for row in base["inputs"]["graphs"]}
    native_graph = verified_graph(records[args.native_group])
    alternative_graph = verified_graph(records[args.alternative_group])
    if tuple(map(int, native_graph["leaves"])) != tuple(map(int, alternative_graph["leaves"])):
        raise ValueError("source leaf partitions differ")
    native_nodes = {int(node["id"]): node for node in native_graph["dag"]}
    alt_nodes = {int(node["id"]): node for node in alternative_graph["dag"]}
    source = native_nodes[args.source_node]
    alternative = alt_nodes[args.alternative_node]
    source_children = child_regions(native_graph, args.source_node)
    alt_children = child_regions(alternative_graph, args.alternative_node)
    if source_children != alt_children:
        raise ValueError("parent alternatives do not reference the same direct child regions")
    if int(source["tri"]) != int(alternative["tri"]):
        raise ValueError("parent alternatives do not have equal triangle counts")
    for bound in ("center", "radius"):
        left = source["bounds"][bound]
        right = alternative["bounds"][bound]
        left_values = left if isinstance(left, list) else [left]
        right_values = right if isinstance(right, list) else [right]
        if len(left_values) != len(right_values) or any(
                abs(float(a) - float(b)) > 2e-5
                for a, b in zip(left_values, right_values)):
            raise ValueError(f"parent alternatives differ in {bound}")

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    variants = {
        "native": make_variant(base, native_graph, args.native_group, None, None),
        "alternative": make_variant(base, native_graph, args.native_group, alternative_graph,
                                     (args.source_node, args.alternative_node,
                                      args.alternative_group)),
    }
    for name, payload in variants.items():
        payload["inputHashes"] = {
            "baseCutJson": sha256(args.base_cut),
            "nativeGraph": records[args.native_group]["sha256"],
            "alternativeGraph": records[args.alternative_group]["sha256"],
            "nativeMmb": records[args.native_group]["mmbSha256"],
            "alternativeMmb": records[args.alternative_group]["mmbSha256"],
        }
        path = out_dir / f"{name}.json"
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"{name}: {payload['triangleCount']} triangles, {len(payload['chosen'])} patches -> {path}")


if __name__ == "__main__":
    main()
