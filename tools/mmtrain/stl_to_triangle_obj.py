#!/usr/bin/env python3
"""Convert ASCII or binary STL triangles to a triangle-soup OBJ carrier."""

import argparse
import struct
from pathlib import Path


def triangles_from_stl(payload: bytes):
    if len(payload) >= 84:
        count = struct.unpack_from("<I", payload, 80)[0]
        if 84 + 50 * count == len(payload):
            for index in range(count):
                row = struct.unpack_from("<12fH", payload, 84 + 50 * index)
                yield [[format(row[3 + 3 * corner + axis], ".9g") for axis in range(3)]
                       for corner in range(3)]
            return

    vertices = []
    for line_number, line in enumerate(payload.decode("ascii").splitlines(), start=1):
        fields = line.split()
        if fields and fields[0].lower() == "vertex":
            if len(fields) != 4:
                raise ValueError(f"expected 3 coordinates on line {line_number}")
            vertices.append(fields[1:4])
    if not vertices or len(vertices) % 3:
        raise ValueError(f"ASCII STL has {len(vertices)} vertex rows, not whole triangles")
    for start in range(0, len(vertices), 3):
        yield vertices[start:start + 3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    triangles = list(triangles_from_stl(args.source.read_bytes()))
    if not triangles:
        raise ValueError("STL contains no triangles")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="ascii", newline="\n") as stream:
        for triangle in triangles:
            for point in triangle:
                stream.write("v " + " ".join(point) + "\n")
        for index in range(len(triangles)):
            first = 3 * index + 1
            stream.write(f"f {first} {first + 1} {first + 2}\n")
    print(f"triangles={len(triangles)} output={args.output} bytes={args.output.stat().st_size}")


if __name__ == "__main__":
    main()
