#!/usr/bin/env python3
"""Rewrite an MMB node table with a lossless node order.

Only node IDs, parent/child references, and the offset table change.  Vertex
indices, node payloads, roots/leaves, and all geometry bytes are preserved.
This is a research artifact for validating the page-locality screen; it does
not change the public format or renderer API.
"""

import argparse
import struct
from pathlib import Path

from analyze_mmb_page_locality import (HEADER, NODE_HEADER, order_ids, read_graph)


UINT32_MAX = (1 << 32) - 1


def rewrite(input_path, output_path, strategy):
    blob = input_path.read_bytes()
    graph = read_graph(input_path)
    nodes = graph["nodes"]
    node_count = len(nodes)
    order = order_ids(graph, strategy)
    if len(order) != node_count or set(order) != set(range(node_count)):
        raise ValueError("node order is not a permutation")
    new_id = {old: new for new, old in enumerate(order)}

    magic, version, count, root_count, leaf_count, _levels, _base, _vertices = \
        HEADER.unpack_from(blob)
    if count != node_count:
        raise ValueError("node count changed while parsing")
    cursor = HEADER.size
    roots_offset = cursor
    cursor += 4 * root_count
    leaves_offset = cursor
    cursor += 4 * leaf_count
    generated_count, = struct.unpack_from("<I", blob, cursor)
    cursor += 4 + generated_count * {4: 24, 5: 36, 6: 36, 7: 40}[version]
    position_count, = struct.unpack_from("<I", blob, cursor)
    cursor += 4 + position_count * 4
    offsets_offset = cursor
    offsets = list(struct.unpack_from(f"<{node_count + 1}Q", blob, offsets_offset))
    prefix = bytearray(blob[:offsets_offset])

    for i in range(root_count):
        old = struct.unpack_from("<I", prefix, roots_offset + 4 * i)[0]
        struct.pack_into("<I", prefix, roots_offset + 4 * i, new_id[old])
    for i in range(leaf_count):
        old = struct.unpack_from("<I", prefix, leaves_offset + 4 * i)[0]
        struct.pack_into("<I", prefix, leaves_offset + 4 * i, new_id[old])

    records = []
    for old_id in order:
        record = bytearray(blob[offsets[old_id]:offsets[old_id + 1]])
        parent, = struct.unpack_from("<I", record, 4)
        if parent != UINT32_MAX:
            struct.pack_into("<I", record, 4, new_id[parent])
        child_count, = struct.unpack_from("<I", record, 16)
        for i in range(child_count):
            child_offset = NODE_HEADER + 4 * i
            child, = struct.unpack_from("<I", record, child_offset)
            struct.pack_into("<I", record, child_offset, new_id[child])
        records.append(record)

    records_start = len(prefix) + 8 * (node_count + 1)
    new_offsets = []
    cursor = records_start
    for record in records:
        new_offsets.append(cursor)
        cursor += len(record)
    new_offsets.append(cursor)
    output = bytearray(prefix)
    output.extend(struct.pack(f"<{node_count + 1}Q", *new_offsets))
    for record in records:
        output.extend(record)
    if len(output) != len(blob):
        raise ValueError("lossless rewrite changed total size")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(output)

    checked = read_graph(output_path)
    for node in checked["nodes"]:
        if node["parent"] != UINT32_MAX and node["id"] not in checked["nodes"][node["parent"]]["children"]:
            raise ValueError(f"invalid rewritten parent link at {node['id']}")
    return {"input_bytes": len(blob), "output_bytes": len(output),
            "nodes": node_count, "strategy": strategy}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--strategy", choices=("level", "subtree"), required=True)
    args = parser.parse_args()
    print(rewrite(args.input, args.output, args.strategy))


if __name__ == "__main__":
    main()
