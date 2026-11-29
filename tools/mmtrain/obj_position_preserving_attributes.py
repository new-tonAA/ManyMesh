#!/usr/bin/env python3
"""Rewrite OBJ positions while retaining UV/material data and updating normals."""

import hashlib
import shutil
from pathlib import Path

import numpy as np


def _resolve_obj_index(raw, count):
    index = int(raw)
    resolved = index - 1 if index > 0 else count + index
    if resolved < 0 or resolved >= count:
        raise ValueError(f"OBJ index {raw} outside array of length {count}")
    return resolved


def _parse_geometry(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    positions, faces, face_tokens, vn_count = [], [], [], 0
    for line in lines:
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "v":
            if len(fields) != 4:
                raise ValueError("position-preserving OBJ writer expects xyz-only vertex records")
            positions.append([float(value) for value in fields[1:4]])
        elif fields[0] == "vn":
            vn_count += 1
        elif fields[0] == "f":
            tokens = [token.split("/") for token in fields[1:]]
            if len(tokens) != 3:
                raise ValueError("OBJ must contain triangles only")
            faces.append([_resolve_obj_index(token[0], len(positions)) for token in tokens])
            face_tokens.append(tokens)
    return lines, np.asarray(positions, dtype=np.float64), np.asarray(faces, dtype=np.int64), face_tokens, vn_count


def serialize_obj_positions(template_path, output_path, positions, expected_faces):
    """Preserve OBJ records except xyz positions and geometry-derived `vn` values.

    Every referenced normal index must have a consistent winding-derived normal
    across all faces using it. Relative MTL files are copied beside the output.
    The output keeps original face and UV indices unchanged.
    """
    template_path, output_path = Path(template_path), Path(output_path)
    lines, base, faces, face_tokens, normal_count = _parse_geometry(template_path)
    positions = np.asarray(positions, dtype=np.float64)
    expected_faces = np.asarray(expected_faces, dtype=np.int64)
    if positions.shape != base.shape or not np.isfinite(positions).all():
        raise ValueError("position array does not match OBJ vertex count or contains non-finite values")
    if not np.array_equal(faces, expected_faces):
        raise ValueError("template face indices/order do not match the frozen geometry")

    generated_normals = {}
    if normal_count:
        for face_id, (face, tokens) in enumerate(zip(faces, face_tokens)):
            tri = positions[face]
            normal = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            norm = float(np.linalg.norm(normal))
            if not np.isfinite(norm) or norm <= 1e-20:
                raise ValueError(f"degenerate face while updating OBJ normals: {face_id}")
            normal /= norm
            corner_normals = []
            for token in tokens:
                if len(token) < 3 or not token[2]:
                    raise ValueError("OBJ has incomplete normal indices")
                corner_normals.append(_resolve_obj_index(token[2], normal_count))
            if len(set(corner_normals)) != 1:
                raise ValueError(f"face {face_id} does not use one flat normal")
            index = corner_normals[0]
            old = generated_normals.get(index)
            if old is not None and not np.allclose(old, normal, rtol=0, atol=1e-7):
                raise ValueError(f"normal index {index + 1} is shared by non-coplanar faces")
            generated_normals[index] = normal

    output_path.parent.mkdir(parents=True, exist_ok=True)
    out_lines, vertex_index, normal_index = [], 0, 0
    for line in lines:
        fields = line.split()
        if fields and fields[0] == "v":
            p = positions[vertex_index]
            out_lines.append("v %.17g %.17g %.17g" % tuple(p))
            vertex_index += 1
        elif fields and fields[0] == "vn":
            normal = generated_normals.get(normal_index)
            if normal is None:
                # Keep unused template normals unchanged.
                out_lines.append(line)
            else:
                out_lines.append("vn %.17g %.17g %.17g" % tuple(normal))
            normal_index += 1
        elif fields and fields[0] == "mtllib":
            copied = []
            for name in fields[1:]:
                source = (template_path.parent / name).resolve()
                if not source.is_file():
                    raise FileNotFoundError(f"OBJ material library not found: {source}")
                destination = output_path.parent / source.name
                if source.resolve() != destination.resolve():
                    shutil.copyfile(source, destination)
                copied.append(source.name)
            out_lines.append("mtllib " + " ".join(copied))
        else:
            out_lines.append(line)
    if vertex_index != len(positions) or normal_index != normal_count:
        raise ValueError("OBJ record counts changed during serialization")
    output_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8", newline="\n")
    return {
        "template_sha256": hashlib.sha256(template_path.read_bytes()).hexdigest(),
        "output_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "vertex_count": len(positions), "face_count": len(faces),
        "uv_record_count": sum(line.startswith("vt ") for line in lines),
        "normal_record_count": normal_count,
        "material_library_count": sum(line.startswith("mtllib ") for line in lines),
        "material_use_count": sum(line.startswith("usemtl ") for line in lines),
        "recomputed_normal_count": len(generated_normals),
    }
