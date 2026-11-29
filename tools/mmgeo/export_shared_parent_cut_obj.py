#!/usr/bin/env python3
"""Export an audited parent-cut PLY to OBJ with the source scene's materials."""

from __future__ import annotations

import argparse
import hashlib
import shutil
from pathlib import Path

from audit_mixed_group_cut_geometry import load_ply, parse_obj_import_order


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def export(ply_path: Path, source_obj: Path, output_obj: Path) -> dict:
    vertices, faces = load_ply(ply_path)
    _, _, mesh_keys = parse_obj_import_order(source_obj)
    if any(int(row[4]) >= len(mesh_keys) for row in faces):
        raise ValueError("PLY submesh ID has no matching source OBJ material")
    output_obj.parent.mkdir(parents=True, exist_ok=True)
    mtl_path = source_obj.with_suffix(".mtl")
    if not mtl_path.is_file():
        raise FileNotFoundError(mtl_path)
    shutil.copyfile(mtl_path, output_obj.parent / mtl_path.name)

    records = [tuple(float(value) for value in row) for row in vertices]
    with output_obj.open("w", encoding="ascii", newline="\n") as stream:
        stream.write(f"mtllib {mtl_path.name}\n")
        for x, y, z, *_ in records:
            stream.write(f"v {x:.9g} {y:.9g} {z:.9g}\n")
        for *_, u, v in records:
            stream.write(f"vt {u:.9g} {v:.9g}\n")
        for _, _, _, nx, ny, nz, _, _ in records:
            stream.write(f"vn {nx:.9g} {ny:.9g} {nz:.9g}\n")
        active_submesh = None
        for a, b, c, _material, submesh in faces:
            submesh = int(submesh)
            if submesh != active_submesh:
                object_name, material_name = mesh_keys[submesh]
                stream.write(f"o {object_name}\nusemtl {material_name}\n")
                active_submesh = submesh
            indices = (int(a) + 1, int(b) + 1, int(c) + 1)
            stream.write("f " + " ".join(f"{index}/{index}/{index}" for index in indices) + "\n")
    return {"ply": str(ply_path.resolve()), "plySha256": sha256(ply_path),
            "obj": str(output_obj.resolve()), "objSha256": sha256(output_obj),
            "vertexCount": len(vertices), "faceCount": len(faces),
            "sourceObjSha256": sha256(source_obj), "sourceMtlSha256": sha256(mtl_path),
            "submeshCount": len(mesh_keys)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_obj", type=Path)
    parser.add_argument("ply", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(export(args.ply, args.source_obj, args.out))


if __name__ == "__main__":
    main()
