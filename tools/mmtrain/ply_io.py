"""Small NumPy-only reader for binary little-endian triangular PLY files."""

from pathlib import Path

import numpy as np


def load_binary_xyz_ply(path):
    scalar_types = {"char": "i1", "uchar": "u1", "short": "<i2", "ushort": "<u2",
                    "int": "<i4", "uint": "<u4", "float": "<f4", "double": "<f8"}
    with Path(path).open("rb") as stream:
        header = []
        while True:
            line = stream.readline()
            if not line:
                raise ValueError(f"unterminated PLY header: {path}")
            header.append(line.decode("ascii").strip())
            if header[-1] == "end_header":
                break
        if "format binary_little_endian 1.0" not in header:
            raise ValueError("Expected binary little-endian PLY")
        vertex_count = next(int(line.split()[2]) for line in header
                            if line.startswith("element vertex "))
        face_count = next(int(line.split()[2]) for line in header
                          if line.startswith("element face "))
        vertex_properties, face_properties = [], []
        active_element = None
        for line in header:
            if line.startswith("element vertex "):
                active_element = "vertex"
            elif line.startswith("element face "):
                active_element = "face"
            elif line.startswith("element "):
                active_element = None
            elif line.startswith("property ") and active_element == "vertex":
                fields = line.split()
                if len(fields) != 3 or fields[1] not in scalar_types:
                    raise ValueError(f"Unsupported PLY vertex property: {line}")
                vertex_properties.append((fields[2], scalar_types[fields[1]]))
            elif line.startswith("property ") and active_element == "face":
                face_properties.append(line.split())
        names = [name for name, _dtype in vertex_properties]
        if not all(name in names for name in ("x", "y", "z")):
            raise ValueError(f"PLY has no XYZ vertex fields: {names}")
        dtype = np.dtype(vertex_properties)
        vertex_bytes = stream.read(dtype.itemsize * vertex_count)
        if len(vertex_bytes) != dtype.itemsize * vertex_count:
            raise ValueError("Truncated PLY vertex array")
        records = np.frombuffer(vertex_bytes, dtype=dtype, count=vertex_count)
        positions = np.column_stack((records["x"], records["y"], records["z"])).astype(np.float64)
        lists = [item for item in face_properties if len(item) == 5 and item[1] == "list"]
        if len(lists) != 1:
            raise ValueError(f"Expected one PLY face index list: {face_properties}")
        scalar_face_properties = [item for item in face_properties if len(item) == 3]
        if any(item[1] not in scalar_types for item in scalar_face_properties):
            raise ValueError(f"Unsupported PLY scalar face property: {scalar_face_properties}")
        _property, _list, count_type, index_type, _name = lists[0]
        if count_type not in scalar_types or index_type not in scalar_types:
            raise ValueError("Unsupported PLY face index types")
        count_dtype = np.dtype(scalar_types[count_type])
        index_dtype = np.dtype(scalar_types[index_type])
        faces = np.empty((face_count, 3), dtype=np.int64)
        for face_id in range(face_count):
            raw_count = stream.read(count_dtype.itemsize)
            if len(raw_count) != count_dtype.itemsize:
                raise ValueError("Truncated PLY face count")
            count = int(np.frombuffer(raw_count, dtype=count_dtype, count=1)[0])
            if count != 3:
                raise ValueError("Expected triangular faces")
            raw_indices = stream.read(index_dtype.itemsize * 3)
            if len(raw_indices) != index_dtype.itemsize * 3:
                raise ValueError("Truncated PLY face indices")
            faces[face_id] = np.frombuffer(raw_indices, dtype=index_dtype, count=3)
            extra_bytes = sum(np.dtype(scalar_types[item[1]]).itemsize
                              for item in scalar_face_properties)
            if len(stream.read(extra_bytes)) != extra_bytes:
                raise ValueError("Truncated PLY scalar face properties")
    if not np.isfinite(positions).all() or (faces.size and
            (faces.min() < 0 or faces.max() >= vertex_count)):
        raise ValueError("Invalid PLY geometry")
    return positions, faces
