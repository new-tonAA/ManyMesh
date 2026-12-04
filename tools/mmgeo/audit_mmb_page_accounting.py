#!/usr/bin/env python3
"""Audit selected MMB node pages without changing the MMB format.

This is deliberately an offline accounting tool.  It does not decode or
rewrite a graph and its lower-bound number is not a proposed wire format.
"""

import argparse
import hashlib
import json
import struct
from pathlib import Path


PAGE_SIZES = (1024, 4096, 16384, 65536, 262144)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def account(blob_path, graph_path):
    blob = Path(blob_path).read_bytes()
    graph = json.loads(Path(graph_path).read_text(encoding="utf-8"))
    node_count = int(graph["nodes"])
    roots = len(graph["roots"])
    leaves = len(graph["leaves"])
    cursor = 36 + 4 * (roots + leaves)
    generated_count, = struct.unpack_from("<I", blob, cursor)
    cursor += 4 + generated_count * 40
    position_count, = struct.unpack_from("<I", blob, cursor)
    cursor += 4 + position_count * 4
    offsets = struct.unpack_from(f"<{node_count + 1}Q", blob, cursor)
    if offsets[0] < cursor + (node_count + 1) * 8 or offsets[-1] != len(blob):
        raise ValueError("MMB offset table does not match the serialized blob")

    source_vertices = int(graph["sourceVertices"])
    selected_nodes = [int(node) for node in graph["selectedNodes"]]
    selected_source = set()
    selected_generated = set()
    for node_id in selected_nodes:
        if not 0 <= node_id < node_count:
            raise ValueError(f"selected node {node_id} is out of range")
        start = offsets[node_id]
        child_count, index_count = struct.unpack_from("<II", blob, start + 16)
        indices_offset = start + 184 + 4 * child_count
        indices = struct.unpack_from(f"<{index_count}I", blob, indices_offset)
        selected_source.update(index for index in indices if index < source_vertices)
        selected_generated.update(index for index in indices if index >= source_vertices)

    pages = {}
    for page_size in PAGE_SIZES:
        ranges = []
        first = 0
        while first < node_count:
            start = offsets[first]
            last = first
            while last + 2 <= node_count and offsets[last + 2] - start <= page_size:
                last += 1
            end = last + 1
            ranges.append((first, end, start, offsets[end]))
            first = end
        selected_pages = [i for i, (first, end, _start, _stop) in enumerate(ranges)
                          if any(first <= node < end for node in selected_nodes)]
        payload = sum(ranges[i][3] - ranges[i][2] for i in selected_pages)
        pages[str(page_size)] = {
            "range_request_count": len(selected_pages),
            "selected_page_payload_bytes": payload,
            "selected_page_payload_fraction": payload / max(1, offsets[-1] - offsets[0]),
            "optimistic_sparse_source_lower_bound_bytes": (
                offsets[0] + payload + 12 * len(selected_source)),
            "optimistic_sparse_source_lower_bound_fraction": (
                (offsets[0] + payload + 12 * len(selected_source)) / len(blob)),
        }

    return {
        "mmb_sha256": digest(blob_path),
        "graph_json_sha256": digest(graph_path),
        "mmb_bytes": len(blob),
        "selected_face_count": int(graph["selectedTriangles"]),
        "source_vertices": source_vertices,
        "generated_vertices": int(generated_count),
        "selected_unique_source_vertices": len(selected_source),
        "selected_generated_vertices_referenced": len(selected_generated),
        "source_vertex_slot_fraction_saved": 1.0 - len(selected_source) / max(1, source_vertices),
        "metadata_prefix_bytes_through_node_offsets": offsets[0],
        "node_payload_bytes": offsets[-1] - offsets[0],
        "page_sizes": pages,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", action="append", required=True,
                        help="NAME=MMB_PATH:GRAPH_JSON_PATH")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = {}
    for spec in args.case:
        name, paths = spec.split("=", 1)
        blob, graph = paths.rsplit(":", 1)
        result[name] = account(blob, graph)
    encoded = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(encoded, encoding="utf-8")
    print(encoded, end="")


if __name__ == "__main__":
    main()
