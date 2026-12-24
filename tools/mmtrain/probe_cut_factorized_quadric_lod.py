#!/usr/bin/env python3
"""Probe Cut-Factorized Quadric LOD on the exposed Monkey cut.

This is a cheap development falsification gate for
tools/mmtrain/CUT_FACTORIZED_QUADRIC_LOD_CANDIDATE_CARD_20261224.md.
It builds a fixed source-face-to-cut-face plane quadratic, computes each
selected node's boundary Schur complement and interior affine response, and
compares original, interior-only, seam-relaxed, and direct-global solutions.
It does not render images or claim a method result.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import struct
import sys
import time

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "out"
OBJ = OUT / "cvr-dp-monkey-20261214/monkey-positions.obj"
CUT = OUT / "cvr-dp-monkey-20261214/position-default"
GRAPH = CUT / "lod_graph.json"
MMB = CUT / "lod_graph.mmb"
SELECTED = CUT / "selected.ply"
CARD = HERE / "CUT_FACTORIZED_QUADRIC_LOD_CANDIDATE_CARD_20261224.md"
RESULT = OUT / "cut-factorized-quadric-lod-20261224.json"


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_obj(path):
    raw_positions, faces = [], []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "v":
            raw_positions.append([float(value) for value in fields[1:4]])
        elif fields[0] == "f":
            ids = [int(value.split("/")[0]) - 1 for value in fields[1:]]
            for index in range(1, len(ids) - 1):
                faces.append([ids[0], ids[index], ids[index + 1]])
    # mmgeo imports the fixture with aiProcess_JoinIdenticalVertices; its source
    # index order is first use in the face stream, not the v-declaration order.
    order = {}
    for face in faces:
        for vertex in face:
            if vertex not in order:
                order[vertex] = len(order)
    require(len(order) == len(raw_positions), "OBJ has unreferenced vertices")
    positions = np.empty((len(order), 3), dtype=np.float64)
    for source_id, imported_id in order.items():
        positions[imported_id] = raw_positions[source_id]
    imported_faces = np.asarray(
        [[order[vertex] for vertex in face] for face in faces], dtype=np.int64)
    return positions, imported_faces


def load_ply(path):
    scalar_types = {"char": "i1", "uchar": "u1", "short": "<i2",
                    "ushort": "<u2", "int": "<i4", "uint": "<u4",
                    "float": "<f4", "double": "<f8"}
    with Path(path).open("rb") as stream:
        header = []
        while True:
            line = stream.readline()
            if not line:
                raise ValueError(f"unterminated PLY header: {path}")
            header.append(line.decode("ascii").strip())
            if header[-1] == "end_header":
                break
        vertex_count = next(int(line.split()[2]) for line in header
                            if line.startswith("element vertex "))
        face_count = next(int(line.split()[2]) for line in header
                          if line.startswith("element face "))
        vertex_properties = []
        active = None
        face_header = None
        face_scalar_bytes = 0
        for line in header:
            if line.startswith("element vertex "):
                active = "vertex"
            elif line.startswith("element face "):
                active = "face"
            elif line.startswith("element "):
                active = None
            elif line.startswith("property ") and active == "vertex":
                fields = line.split()
                vertex_properties.append((fields[2], scalar_types[fields[1]]))
            elif line.startswith("property ") and active == "face":
                fields = line.split()
                if fields[1] == "list":
                    face_header = line
                else:
                    face_scalar_bytes += np.dtype(scalar_types[fields[1]]).itemsize
        dtype = np.dtype(vertex_properties)
        records = np.frombuffer(stream.read(dtype.itemsize * vertex_count),
                                dtype=dtype, count=vertex_count)
        positions = np.column_stack(
            [records[name] for name in ("x", "y", "z")]).astype(np.float64)
        require(face_header is not None, "PLY face list missing")
        _property, _list, count_type, index_type, _name = face_header.split()
        count_dtype = np.dtype(scalar_types[count_type])
        index_dtype = np.dtype(scalar_types[index_type])
        faces = np.empty((face_count, 3), dtype=np.int64)
        for face_id in range(face_count):
            count = int(np.frombuffer(
                stream.read(count_dtype.itemsize), dtype=count_dtype, count=1)[0])
            require(count == 3, "selected.ply is not triangular")
            faces[face_id] = np.frombuffer(
                stream.read(index_dtype.itemsize * 3), dtype=index_dtype, count=3)
            if face_scalar_bytes:
                require(len(stream.read(face_scalar_bytes)) == face_scalar_bytes,
                        "truncated PLY face properties")
    return positions, faces


def read_mmb(path, node_ids):
    blob = Path(path).read_bytes()
    cursor = 0

    def take_u32():
        nonlocal cursor
        value = struct.unpack_from("<I", blob, cursor)[0]
        cursor += 4
        return value

    magic = take_u32()
    version = take_u32()
    node_count = take_u32()
    root_count = take_u32()
    leaf_count = take_u32()
    _level_count = take_u32()
    _base_triangles = struct.unpack_from("<Q", blob, cursor)[0]
    cursor += 8
    vertex_count = take_u32()
    require(magic == 0x474C4D4D and version == 7, "unsupported MMB")
    roots = list(struct.unpack_from(f"<{root_count}I", blob, cursor))
    cursor += root_count * 4
    leaves = list(struct.unpack_from(f"<{leaf_count}I", blob, cursor))
    cursor += leaf_count * 4
    generated_count = take_u32()
    generated = []
    for _ in range(generated_count):
        row = struct.unpack_from("<I9f", blob, cursor)
        generated.append(np.asarray(row[1:4], dtype=np.float64))
        cursor += 40
    position_id_count = take_u32()
    position_ids = list(struct.unpack_from(f"<{position_id_count}I", blob, cursor))
    cursor += position_id_count * 4
    require(position_id_count == vertex_count, "position id count mismatch")
    offsets = list(struct.unpack_from(f"<{node_count + 1}Q", blob, cursor))
    nodes = {}
    for node_id in set(node_ids):
        pos = offsets[node_id]
        level, parent, material, submesh, child_count, index_count = struct.unpack_from(
            "<6I", blob, pos)
        pos += 184
        children = list(struct.unpack_from(f"<{child_count}I", blob, pos))
        pos += child_count * 4
        indices = np.frombuffer(blob, dtype="<u4", count=index_count,
                                offset=pos).astype(np.int64)
        require(len(indices) % 3 == 0, "non-triangle node")
        nodes[node_id] = {
            "level": level,
            "parent": parent,
            "children": children,
            "triangles": indices.reshape(-1, 3),
        }
    return {
        "vertexCount": vertex_count,
        "sourceCount": vertex_count - generated_count,
        "generated": generated,
        "positionIds": np.asarray(position_ids, dtype=np.int64),
        "roots": roots,
        "leaves": leaves,
        "nodes": nodes,
    }


def face_arrays(positions, faces):
    tri = positions[np.asarray(faces)]
    a, b, c = tri.transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    area = np.linalg.norm(cross, axis=1)
    return tri, area, cross


def closest_barycentric(points, triangles):
    """Closest point on each triangle and its barycentric weights."""
    points = np.asarray(points, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.float64)
    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    v0 = b - a
    v1 = c - a
    normal = np.cross(v0, v1)
    n2 = np.einsum("ij,ij->i", normal, normal)
    n2 = np.where(n2 > 0, n2, 1.0)
    ap = points - a
    t_plane = np.einsum("ij,ij->i", ap, normal) / n2
    q_plane = points - t_plane[:, None] * normal
    v2 = q_plane - a
    d00 = np.einsum("ij,ij->i", v0, v0)
    d01 = np.einsum("ij,ij->i", v0, v1)
    d11 = np.einsum("ij,ij->i", v1, v1)
    d20 = np.einsum("ij,ij->i", v2, v0)
    d21 = np.einsum("ij,ij->i", v2, v1)
    denom = d00 * d11 - d01 * d01
    denom = np.where(np.abs(denom) > 1e-30, denom, 1.0)
    beta = (d11 * d20 - d01 * d21) / denom
    gamma = (d00 * d21 - d01 * d20) / denom
    alpha = 1.0 - beta - gamma
    inside = (alpha >= 0.0) & (beta >= 0.0) & (gamma >= 0.0)
    bary = np.stack([alpha, beta, gamma], axis=1)
    plane_d2 = np.sum((q_plane - points) ** 2, axis=1)
    best_d2 = np.where(inside, plane_d2, np.inf)
    best = bary.copy()
    for i, j in ((0, 1), (1, 2), (2, 0)):
        start, end = triangles[:, i], triangles[:, j]
        edge = end - start
        edge2 = np.einsum("ij,ij->i", edge, edge)
        edge2 = np.where(edge2 > 0, edge2, 1.0)
        t = np.clip(np.einsum("ij,ij->i", points - start, edge) / edge2, 0.0, 1.0)
        q = start + t[:, None] * edge
        d2 = np.sum((points - q) ** 2, axis=1)
        weights = np.zeros_like(bary)
        weights[:, i] = 1.0 - t
        weights[:, j] = t
        take = d2 < best_d2
        best_d2 = np.where(take, d2, best_d2)
        best = np.where(take[:, None], weights, best)
    require(float(np.max(np.abs(best.sum(axis=1) - 1.0))) < 1e-8,
            "barycentric normalization")
    return np.sqrt(np.maximum(best_d2, 0.0)), best


def signed_volume(points, faces):
    tri = points[np.asarray(faces)]
    return float(np.sum(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2]))) / 6.0)


class Surface:
    """Exact AABB tree for closest triangle queries."""

    def __init__(self, points, faces):
        self.points = np.asarray(points, dtype=np.float64)
        self.faces = np.asarray(faces, dtype=np.int64)
        self.tri = self.points[self.faces]
        a, b, c = self.tri.transpose(1, 0, 2)
        normal = np.cross(b - a, c - a)
        self.area = np.linalg.norm(normal, axis=1)
        self.areas = np.where(self.area > 0, self.area, 1.0)
        self.normals = normal / self.areas[:, None]
        centers = self.tri.mean(axis=1)
        count = 1 << (len(self.faces) - 1).bit_length()
        ids = np.arange(count)[None, :] % len(self.faces)
        while ids.shape[1] > 1:
            pts = centers[ids]
            axis = np.ptp(pts, axis=1).argmax(axis=1)
            values = np.take_along_axis(
                pts, axis[:, None, None], axis=2)[:, :, 0]
            ids = np.take_along_axis(
                ids, np.argsort(values, axis=1, kind="stable"), axis=1)
            ids = ids.reshape(len(ids) * 2, -1)
        self.ids = ids.ravel()
        low = self.tri[self.ids].min(axis=1)
        high = self.tri[self.ids].max(axis=1)
        self.boxes = []
        while len(low) > 1:
            self.boxes.append((low, high))
            low = np.minimum(low[::2], low[1::2])
            high = np.maximum(high[::2], high[1::2])
        self.boxes.reverse()

    @staticmethod
    def _box_sq(points, low, high):
        delta = np.maximum(0.0, np.maximum(low - points, points - high))
        return np.einsum("ij,ij->i", delta, delta)

    def closest(self, points):
        points = np.asarray(points, dtype=np.float64)
        if len(points) > 256:
            return np.concatenate([
                self.closest(points[start:start + 256])
                for start in range(0, len(points), 256)
            ])
        nodes = np.zeros(len(points), dtype=np.int64)
        for low, high in self.boxes:
            left = nodes * 2
            dl = self._box_sq(points, low[left], high[left])
            dr = self._box_sq(points, low[left + 1], high[left + 1])
            nodes = left + (dr < dl)
        upper = closest_barycentric(points, self.tri[self.ids[nodes]])[0] ** 2
        nodes.fill(0)
        query = np.arange(len(points))
        for low, high in self.boxes:
            nodes = (2 * nodes[:, None] + [0, 1]).ravel()
            query = np.repeat(query, 2)
            keep = self._box_sq(points[query], low[nodes], high[nodes]) <= upper[query] + 1e-14
            query, nodes = query[keep], nodes[keep]
        faces = self.ids[nodes]
        d = closest_barycentric(points[query], self.tri[faces])[0] ** 2
        order = np.lexsort((faces, d, query))
        query_sorted = query[order]
        first = np.unique(query_sorted, return_index=True)[1]
        distance = np.full(len(points), np.inf)
        nearest = np.full(len(points), len(self.faces), dtype=np.int64)
        distance[query_sorted[first]] = d[order][first]
        nearest[query_sorted[first]] = faces[order][first]
        require(np.all(nearest < len(self.faces)), "nearest face missing")
        return nearest

    def surface_metrics(self, points, source_normals=None):
        nearest = self.closest(points)
        dist, bary = closest_barycentric(points, self.tri[nearest])
        if source_normals is None:
            normal_error = np.zeros(len(points))
        else:
            dot = np.abs(np.einsum("ij,ij->i", source_normals, self.normals[nearest]))
            normal_error = 1.0 - np.clip(dot, 0.0, 1.0)
        return {
            "nearest": nearest,
            "bary": bary,
            "distance": dist,
            "normalError": normal_error,
        }


def weighted_mean(values, weights):
    return float(np.sum(values * weights) / np.sum(weights))


def weighted_percentile(values, weights, percentile):
    order = np.argsort(values)
    values = values[order]
    weights = weights[order]
    cdf = np.cumsum(weights) / np.sum(weights)
    return float(values[min(np.searchsorted(cdf, percentile), len(values) - 1)])


def evaluate_surface(source_points, source_faces, cut_points, cut_faces):
    source_surface = Surface(source_points, source_faces)
    cut_surface = Surface(cut_points, cut_faces)
    source_tri, source_area, _ = face_arrays(source_points, source_faces)
    source_centers = source_tri.mean(axis=1)
    source_normals = source_surface.normals
    forward = cut_surface.surface_metrics(source_centers, source_normals)
    cut_tri, cut_area, _ = face_arrays(cut_points, cut_faces)
    cut_centers = cut_tri.mean(axis=1)
    reverse = source_surface.surface_metrics(cut_centers, cut_surface.normals)
    diagonal = float(np.linalg.norm(np.ptp(source_points, axis=0)))
    forward_distance = forward["distance"] / diagonal
    reverse_distance = reverse["distance"] / diagonal
    return {
        "diagonal": diagonal,
        "forwardMean": weighted_mean(forward_distance, source_area),
        "reverseMean": weighted_mean(reverse_distance, cut_area),
        "bidirectionalMean": 0.5 * (
            weighted_mean(forward_distance, source_area) +
            weighted_mean(reverse_distance, cut_area)),
        "forwardP95": weighted_percentile(forward_distance, source_area, 0.95),
        "reverseP95": weighted_percentile(reverse_distance, cut_area, 0.95),
        "forwardMax": float(forward_distance.max()),
        "reverseMax": float(reverse_distance.max()),
        "normalError": 0.5 * (
            weighted_mean(forward["normalError"], source_area) +
            weighted_mean(reverse["normalError"], cut_area)),
        "forwardNormalError": weighted_mean(forward["normalError"], source_area),
        "reverseNormalError": weighted_mean(reverse["normalError"], cut_area),
    }


def canonical_cut(graph, graph_json, source_positions):
    selected_nodes = sorted(map(int, graph_json["selectedNodes"]))
    require(len(selected_nodes) == 79, "unexpected selected node count")
    global_positions = np.vstack([
        source_positions,
        np.asarray(graph["generated"], dtype=np.float64)
        if graph["generated"] else np.zeros((0, 3), dtype=np.float64),
    ])
    require(len(global_positions) == graph["vertexCount"], "global position count")
    position_ids = graph["positionIds"]
    used_global = sorted({
        int(vertex) for node_id in selected_nodes
        for vertex in graph["nodes"][node_id]["triangles"].ravel()
    })
    group_representative = {}
    for global_id in used_global:
        group_representative.setdefault(int(position_ids[global_id]), global_id)
    group_ids = sorted(group_representative)
    group_index = {group_id: index for index, group_id in enumerate(group_ids)}
    cut_positions = np.asarray(
        [global_positions[group_representative[group_id]] for group_id in group_ids],
        dtype=np.float64)
    cut_faces = []
    face_owner = []
    node_vertex_sets = {}
    for node_id in selected_nodes:
        triangles = graph["nodes"][node_id]["triangles"]
        node_set = set()
        for a, b, c in triangles:
            canonical = [
                group_index[int(position_ids[int(vertex)])] for vertex in (a, b, c)
            ]
            cut_faces.append(canonical)
            face_owner.append(node_id)
            node_set.update(canonical)
        node_vertex_sets[node_id] = node_set
    cut_faces = np.asarray(cut_faces, dtype=np.int64)
    face_owner = np.asarray(face_owner, dtype=np.int64)
    require(len(cut_faces) == 7872, "unexpected cut face count")
    require(len(np.unique(cut_faces.reshape(-1))) == len(cut_positions),
            "unused cut vertex")
    unique_faces = {tuple(sorted(face)) for face in cut_faces.tolist()}
    require(len(unique_faces) == len(cut_faces), "duplicate canonical face")
    edge_counts = {}
    for a, b, c in cut_faces:
        for u, v in ((a, b), (b, c), (c, a)):
            key = (min(int(u), int(v)), max(int(u), int(v)))
            edge_counts[key] = edge_counts.get(key, 0) + 1
    require(all(count in (1, 2) for count in edge_counts.values()),
            "cut edge multiplicity")
    external_vertices = {
        vertex for (u, v), count in edge_counts.items() if count == 1
        for vertex in (u, v)
    }
    node_use_count = np.zeros(len(cut_positions), dtype=np.int64)
    for node_set in node_vertex_sets.values():
        for vertex in node_set:
            node_use_count[vertex] += 1
    return {
        "selectedNodes": selected_nodes,
        "positions": cut_positions,
        "faces": cut_faces,
        "faceOwner": face_owner,
        "nodeVertexSets": node_vertex_sets,
        "nodeUseCount": node_use_count,
        "externalVertices": external_vertices,
    }


def build_quadratics(cut, source_points, source_faces):
    positions = cut["positions"]
    faces = cut["faces"]
    face_owner = cut["faceOwner"]
    cut_surface = Surface(positions, faces)
    source_tri, source_area, _ = face_arrays(source_points, source_faces)
    source_centers = source_tri.mean(axis=1)
    cut_tri, cut_area, _ = face_arrays(positions, faces)
    cut_centers = cut_tri.mean(axis=1)
    source_surface = Surface(source_points, source_faces)
    reverse_nearest = source_surface.closest(cut_centers)
    reverse_distance, reverse_bary = closest_barycentric(
        cut_centers, source_surface.tri[reverse_nearest])
    reverse_targets = np.einsum(
        "ij,ijk->ik", reverse_bary, source_surface.tri[reverse_nearest])
    forward_nearest = cut_surface.closest(source_centers)
    forward_distance, forward_bary = closest_barycentric(
        source_centers, cut_surface.tri[forward_nearest])
    bary_uniform = np.full((len(faces), 3), 1.0 / 3.0, dtype=np.float64)
    return {
        "forwardNearestFace": forward_nearest,
        "forwardDistance": forward_distance,
        "reverseDistance": reverse_distance,
        "sampleFace": np.concatenate([forward_nearest, np.arange(len(faces))]),
        "sampleBary": np.vstack([forward_bary, bary_uniform]),
        "sampleTargets": np.vstack([source_centers, reverse_targets]),
        "sampleAreas": np.concatenate([source_area, cut_area]),
        "faceOwner": face_owner,
    }


def build_node_system(node_id, cut, quadratics):
    node_vertex_set = sorted(cut["nodeVertexSets"][node_id])
    local_index = {vertex: index for index, vertex in enumerate(node_vertex_set)}
    local_faces = []
    local_edges = set()
    samples = []
    for face_id, owner in enumerate(cut["faceOwner"]):
        if int(owner) == node_id:
            face = [local_index[int(v)] for v in cut["faces"][face_id]]
            local_faces.append(face)
            for a, b in ((0, 1), (1, 2), (2, 0)):
                local_edges.add((min(face[a], face[b]), max(face[a], face[b])))
            samples.append(face_id)
    # Build node data from source samples whose nearest cut face belongs to this node.
    sample_faces = np.where(
        quadratics["faceOwner"][quadratics["sampleFace"]] == node_id)[0]
    m = len(sample_faces)
    n = len(node_vertex_set)
    h4 = np.zeros((n, n, 3, 3), dtype=np.float64)
    l = np.zeros((n, 3), dtype=np.float64)
    constant = 0.0
    if m:
        nearest = quadratics["sampleFace"][sample_faces]
        bary = quadratics["sampleBary"][sample_faces]
        targets = quadratics["sampleTargets"][sample_faces]
        areas = quadratics["sampleAreas"][sample_faces]
        global_faces = cut["faces"][nearest]
        global_to_local = np.full(len(cut["positions"]), -1, dtype=np.int64)
        for vertex, local in local_index.items():
            global_to_local[vertex] = local
        local_faces_for_sample = global_to_local[global_faces]
        require(np.all(local_faces_for_sample >= 0), "sample mapped outside node")
        for a in range(3):
            rows = local_faces_for_sample[:, a]
            for b in range(3):
                cols = local_faces_for_sample[:, b]
                coeff = areas * bary[:, a] * bary[:, b]
                contrib = coeff[:, None, None] * np.eye(3)[None, :, :]
                np.add.at(h4, (rows, cols), contrib)
            np.add.at(l, rows, -areas[:, None] * bary[:, a, None] * targets)
        constant += float(np.sum(areas * np.einsum("ij,ij->i", targets, targets)))
    h = h4.transpose(0, 2, 1, 3).reshape(3 * n, 3 * n)
    l_flat = l.reshape(3 * n)
    return {
        "nodeId": node_id,
        "vertices": node_vertex_set,
        "localFaces": local_faces,
        "edges": sorted(local_edges),
        "h": h,
        "l": l_flat,
        "constant": constant,
        "sampleCount": int(m),
    }


def add_edge_regularization(system, positions, weight):
    h = system["h"]
    l = system["l"]
    vertices = system["vertices"]
    constant = system["constant"]
    for a, b in system["edges"]:
        delta = positions[vertices[a]] - positions[vertices[b]]
        aa = slice(3 * a, 3 * a + 3)
        bb = slice(3 * b, 3 * b + 3)
        h[aa, aa] += weight * np.eye(3)
        h[bb, bb] += weight * np.eye(3)
        h[aa, bb] -= weight * np.eye(3)
        h[bb, aa] -= weight * np.eye(3)
        l[aa] -= weight * delta
        l[bb] += weight * delta
        constant += weight * float(delta @ delta)
    system["h"] = h
    system["l"] = l
    system["constant"] = constant


def partition_node(node_system, cut):
    vertices = node_system["vertices"]
    external = cut["externalVertices"]
    use_count = cut["nodeUseCount"]
    free_boundary, locked, interior = [], [], []
    for local, vertex in enumerate(vertices):
        if vertex in external:
            locked.append(local)
        elif use_count[vertex] >= 2:
            free_boundary.append(local)
        else:
            interior.append(local)
    return free_boundary, locked, interior


def solve_node_schur(node_system, cut, reg):
    vertices = node_system["vertices"]
    n = len(vertices)
    h = node_system["h"].copy()
    l = node_system["l"].copy()
    for index in range(n):
        h[3 * index:3 * index + 3, 3 * index:3 * index + 3] += reg * np.eye(3)
        l[3 * index:3 * index + 3] += -reg * cut["positions"][vertices[index]]
    constant = node_system["constant"] + reg * float(
        np.sum(cut["positions"][vertices] ** 2))
    free_boundary, locked, interior = partition_node(node_system, cut)
    b_local = free_boundary + locked
    a_local = interior
    b_idx = [3 * i + c for i in b_local for c in range(3)]
    a_idx = [3 * i + c for i in a_local for c in range(3)]
    h_bb = h[np.ix_(b_idx, b_idx)]
    h_ba = h[np.ix_(b_idx, a_idx)]
    h_ab = h[np.ix_(a_idx, b_idx)]
    h_aa = h[np.ix_(a_idx, a_idx)]
    l_b = l[b_idx]
    l_a = l[a_idx]
    if a_idx:
        solved = np.linalg.solve(h_aa, np.column_stack([h_ab, l_a]))
        r = -solved[:, :len(b_idx)]
        t = -solved[:, len(b_idx)]
        h_eff = h_bb + h_ba @ r
        l_eff = l_b + h_ba @ t
        constant_eff = constant - float(l_a @ np.linalg.solve(h_aa, l_a))
    else:
        r = np.zeros((0, len(b_idx)))
        t = np.zeros(0)
        h_eff = h_bb
        l_eff = l_b
        constant_eff = constant
    f_local = free_boundary
    k_local = locked
    f_idx = [3 * i + c for i in range(len(free_boundary)) for c in range(3)]
    k_idx = [3 * (len(free_boundary) + i) + c for i in range(len(locked))
             for c in range(3)]
    h_ff = h_eff[np.ix_(f_idx, f_idx)]
    h_fk = h_eff[np.ix_(f_idx, k_idx)]
    l_f = l_eff[f_idx].copy()
    if k_idx:
        locked_positions = np.concatenate([
            cut["positions"][vertices[local]] for local in k_local
        ])
        l_f += h_fk @ locked_positions
    return {
        "nodeId": node_system["nodeId"],
        "vertices": vertices,
        "freeBoundary": free_boundary,
        "locked": locked,
        "interior": interior,
        "hFull": h,
        "lFull": l,
        "constantFull": constant,
        "hEff": h_eff,
        "lEff": l_eff,
        "r": r,
        "t": t,
        "constantEff": constant_eff,
        "hFF": h_ff,
        "lF": l_f,
        "bLocal": b_local,
        "aLocal": a_local,
    }


def evaluate_node_energy(solved, positions):
    vertices = solved["vertices"]
    local = np.concatenate([positions[vertex] for vertex in vertices])
    return float(local @ solved["hFull"] @ local + 2.0 * solved["lFull"] @ local +
                 solved["constantFull"])


def assemble_direct_system(solved_nodes, cut):
    positions = cut["positions"]
    external = cut["externalVertices"]
    free_vertices = [
        vertex for vertex in range(len(positions)) if vertex not in external
    ]
    free_index = {vertex: index for index, vertex in enumerate(free_vertices)}
    rows, cols, data = [], [], []
    rhs = np.zeros(3 * len(free_vertices))
    constant = 0.0
    for solved in solved_nodes:
        vertices = solved["vertices"]
        n = len(vertices)
        h = solved["hFull"]
        l = solved["lFull"]
        constant += solved["constantFull"]
        free_local = [i for i, vertex in enumerate(vertices) if vertex not in external]
        locked_local = [i for i, vertex in enumerate(vertices) if vertex in external]
        for a in free_local:
            va = free_index[vertices[a]]
            for b in free_local:
                vb = free_index[vertices[b]]
                block = h[3 * a:3 * a + 3, 3 * b:3 * b + 3]
                for r in range(3):
                    for c in range(3):
                        rows.append(3 * va + r)
                        cols.append(3 * vb + c)
                        data.append(block[r, c])
            rhs[3 * va:3 * va + 3] -= l[3 * a:3 * a + 3]
            for b in locked_local:
                block = h[3 * a:3 * a + 3, 3 * b:3 * b + 3]
                rhs[3 * va:3 * va + 3] -= block @ positions[vertices[b]]
    matrix = coo_matrix((data, (rows, cols)),
                        shape=(3 * len(free_vertices), 3 * len(free_vertices))).tocsc()
    solution = spsolve(matrix, rhs)
    require(np.all(np.isfinite(solution)), "direct global solve failed")
    residual_max = float(np.max(np.abs(matrix @ solution - rhs)))
    out = positions.copy()
    for vertex, index in free_index.items():
        out[vertex] = solution[3 * index:3 * index + 3]
    return {
        "positions": out,
        "solution": solution,
        "freeVertices": free_vertices,
        "freeIndex": free_index,
        "constant": constant,
        "nonzeros": int(matrix.nnz),
        "residualMax": residual_max,
    }


def assemble_seam_system(solved_nodes, cut):
    external = cut["externalVertices"]
    seam_vertices = sorted({
        vertex for solved in solved_nodes
        for vertex in solved["vertices"]
        if cut["nodeUseCount"][vertex] >= 2 and vertex not in external
    })
    seam_index = {vertex: index for index, vertex in enumerate(seam_vertices)}
    rows, cols, data = [], [], []
    rhs = np.zeros(3 * len(seam_vertices))
    for solved in solved_nodes:
        vertices = solved["vertices"]
        free_boundary = solved["freeBoundary"]
        h_ff = solved["hFF"]
        l_f = solved["lF"]
        for a, local_a in enumerate(free_boundary):
            va = seam_index[vertices[local_a]]
            for b, local_b in enumerate(free_boundary):
                vb = seam_index[vertices[local_b]]
                block = h_ff[3 * a:3 * a + 3, 3 * b:3 * b + 3]
                for r in range(3):
                    for c in range(3):
                        rows.append(3 * va + r)
                        cols.append(3 * vb + c)
                        data.append(block[r, c])
            rhs[3 * va:3 * va + 3] -= l_f[3 * a:3 * a + 3]
    matrix = coo_matrix((data, (rows, cols)),
                        shape=(3 * len(seam_vertices), 3 * len(seam_vertices))).tocsc()
    solution = spsolve(matrix, rhs)
    require(np.all(np.isfinite(solution)), "seam solve failed")
    free_positions = cut["positions"].copy()
    for vertex, index in seam_index.items():
        free_positions[vertex] = solution[3 * index:3 * index + 3]
    out = free_positions.copy()
    for solved in solved_nodes:
        vertices = solved["vertices"]
        free_boundary = solved["freeBoundary"]
        locked = solved["locked"]
        interior = solved["interior"]
        b_local = solved["bLocal"]
        b_vec = np.concatenate(
            [free_positions[vertices[local]] for local in b_local])
        a_vec = solved["r"] @ b_vec + solved["t"]
        for index, local in enumerate(interior):
            out[vertices[local]] = a_vec[3 * index:3 * index + 3]
    return {
        "positions": out,
        "seamVertices": seam_vertices,
        "seamIndex": seam_index,
        "matrix": matrix,
        "nonzeros": int(matrix.nnz),
    }


def interior_only(solved_nodes, cut):
    out = cut["positions"].copy()
    for solved in solved_nodes:
        vertices = solved["vertices"]
        free_boundary = solved["freeBoundary"]
        locked = solved["locked"]
        interior = solved["interior"]
        b_local = solved["bLocal"]
        a_local = solved["aLocal"]
        if not a_local:
            continue
        b_idx = [3 * local + c for local in b_local for c in range(3)]
        a_idx = [3 * local + c for local in a_local for c in range(3)]
        b_vec = np.concatenate([cut["positions"][vertices[local]] for local in b_local])
        h_aa = solved["hFull"][np.ix_(a_idx, a_idx)]
        h_ab = solved["hFull"][np.ix_(a_idx, b_idx)]
        l_a = solved["lFull"][a_idx]
        x_a = np.linalg.solve(h_aa, -l_a - h_ab @ b_vec)
        for index, local in enumerate(interior):
            out[vertices[local]] = x_a[3 * index:3 * index + 3]
    return out


def guard_metrics(original_positions, positions, faces, diagonal):
    orig_tri = original_positions[faces]
    new_tri = positions[faces]
    orig_cross = np.cross(orig_tri[:, 1] - orig_tri[:, 0],
                          orig_tri[:, 2] - orig_tri[:, 0])
    new_cross = np.cross(new_tri[:, 1] - new_tri[:, 0],
                         new_tri[:, 2] - new_tri[:, 0])
    orig_area = np.linalg.norm(orig_cross, axis=1)
    new_area = np.linalg.norm(new_cross, axis=1)
    dot = np.einsum("ij,ij->i", orig_cross, new_cross)
    denom = orig_area * new_area
    cosine = np.divide(dot, denom, out=np.zeros_like(dot), where=denom > 0)
    displacement = np.linalg.norm(positions - original_positions, axis=1)
    return {
        "minOracleCrossDot": float(dot.min()),
        "minOrientationCosine": float(cosine.min()),
        "minAreaRatio": float((new_area / np.where(orig_area > 0, orig_area, 1.0)).min()),
        "maxAreaRatio": float((new_area / np.where(orig_area > 0, orig_area, 1.0)).max()),
        "maxDisplacement": float(displacement.max()),
        "maxDisplacementNormalized": float(displacement.max() / diagonal),
        "foldedFaces": int(np.sum(dot <= 0.0)),
        "degenerateFaces": int(np.sum(new_area <= 1e-14)),
    }


def total_energy(solved_nodes, positions):
    return float(sum(evaluate_node_energy(solved, positions) for solved in solved_nodes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULT)
    parser.add_argument("--edge-relative", type=float, default=0.02)
    parser.add_argument("--reg-relative", type=float, default=1e-6)
    args = parser.parse_args()
    start = time.perf_counter()
    require(not args.output.exists(), "output receipt is create-only")
    graph_json = json.loads(GRAPH.read_text(encoding="utf-8"))
    graph = read_mmb(MMB, range(graph_json["nodes"]))
    require(graph["sourceCount"] == 7958, "source vertex count")
    source_positions, source_faces = load_obj(OBJ)
    require(len(source_positions) == graph["sourceCount"] and
            len(source_faces) == 15744, "source OBJ mismatch")
    selected_positions, selected_faces = load_ply(SELECTED)
    require(len(selected_positions) == 4022 and len(selected_faces) == 7872,
            "selected.ply fixture mismatch")
    cut = canonical_cut(graph, graph_json, source_positions)
    require(len(cut["positions"]) == len(selected_positions), "cut vertex count")
    distance, _ = cKDTree(cut["positions"]).query(selected_positions, k=1)
    require(float(distance.max()) <= 1e-5, "cut geometry does not match selected.ply")
    original_positions = cut["positions"].copy()
    original_face_set = {tuple(sorted(face)) for face in cut["faces"].tolist()}
    diagonal = float(np.linalg.norm(np.ptp(source_positions, axis=0)))
    require(cut["externalVertices"], "external boundary vertices missing")
    quadratics = build_quadratics(cut, source_positions, source_faces)
    node_systems = [
        build_node_system(node_id, cut, quadratics)
        for node_id in cut["selectedNodes"]
    ]
    # A fixed relative regularization keeps the quadratic system positive definite.
    sample_diagonals = []
    for system in node_systems:
        free_local = [
            local for local, vertex in enumerate(system["vertices"])
            if vertex not in cut["externalVertices"]
        ]
        for local in free_local:
            sample_diagonals.extend(
                np.diag(system["h"][3 * local:3 * local + 3, 3 * local:3 * local + 3]))
    positive_diagonals = [value for value in sample_diagonals if value > 0]
    require(positive_diagonals, "quadratic has no positive diagonal")
    base_diagonal = float(np.median(positive_diagonals))
    edge_weight = args.edge_relative * base_diagonal
    for system in node_systems:
        add_edge_regularization(system, cut["positions"], edge_weight)
    reg_relative = args.reg_relative
    reg = reg_relative * base_diagonal
    solved_nodes = [
        solve_node_schur(system, cut, reg) for system in node_systems
    ]
    original_surface = evaluate_surface(
        source_positions, source_faces, original_positions, cut["faces"])
    # Check the AABB nearest-face query against brute force on two probe points.
    cut_surface_for_check = Surface(original_positions, cut["faces"])
    probe_points = np.vstack([
        source_positions.mean(axis=0)[None, :],
        cut_surface_for_check.tri[0].mean(axis=0)[None, :],
    ])
    for point in probe_points:
        nearest = int(cut_surface_for_check.closest(point[None, :])[0])
        distances, _ = closest_barycentric(
            np.repeat(point[None, :], len(cut["faces"]), axis=0),
            cut_surface_for_check.tri)
        brute = float(distances.min())
        got = float(closest_barycentric(
            point[None, :], cut_surface_for_check.tri[nearest][None, :, :])[0][0])
        require(abs(got - brute) <= 1e-9, "AABB nearest-face check failed")
    interior_positions = interior_only(solved_nodes, cut)
    interior_surface = evaluate_surface(
        source_positions, source_faces, interior_positions, cut["faces"])
    seam_solution = assemble_seam_system(solved_nodes, cut)
    seam_positions = seam_solution["positions"]
    seam_surface = evaluate_surface(
        source_positions, source_faces, seam_positions, cut["faces"])
    direct_solution = assemble_direct_system(solved_nodes, cut)
    direct_positions = direct_solution["positions"]
    direct_surface = evaluate_surface(
        source_positions, source_faces, direct_positions, cut["faces"])
    require(
        {tuple(sorted(face)) for face in cut["faces"].tolist()} == original_face_set,
        "topology changed")
    seam_guards = guard_metrics(original_positions, seam_positions, cut["faces"], diagonal)
    interior_guards = guard_metrics(original_positions, interior_positions, cut["faces"], diagonal)
    direct_guards = guard_metrics(original_positions, direct_positions, cut["faces"], diagonal)
    direct_vector = np.concatenate([
        direct_positions[vertex] for vertex in direct_solution["freeVertices"]
    ])
    direct_position_delta = float(np.max(np.abs(
        direct_vector - direct_solution["solution"])))
    seam_position_delta = float(np.max(np.abs(seam_positions - direct_positions)))
    seam_energy = total_energy(solved_nodes, seam_positions)
    interior_energy = total_energy(solved_nodes, interior_positions)
    direct_energy = total_energy(solved_nodes, direct_positions)
    algebra_position_error = seam_position_delta / max(diagonal, 1e-30)
    algebra_energy_error = abs(seam_energy - direct_energy) / max(
        abs(direct_energy), 1.0)
    improvement_original = (
        original_surface["bidirectionalMean"] - seam_surface["bidirectionalMean"]
    ) / original_surface["bidirectionalMean"]
    improvement_interior = (
        interior_surface["bidirectionalMean"] - seam_surface["bidirectionalMean"]
    ) / interior_surface["bidirectionalMean"]
    normal_no_regression = seam_surface["normalError"] <= original_surface["normalError"] + 1e-12
    guard_ok = (
        seam_guards["foldedFaces"] == 0 and seam_guards["degenerateFaces"] == 0 and
        seam_guards["maxDisplacementNormalized"] <= 0.1)
    algebra_ok = algebra_position_error < 1e-8 and algebra_energy_error < 1e-10
    constraints_ok = guard_ok and normal_no_regression and (
        seam_guards["minAreaRatio"] <= 2.0 and seam_guards["maxAreaRatio"] >= 0.5)
    gate_pass = (
        algebra_ok and constraints_ok and
        improvement_original >= 0.05 and improvement_interior >= 0.02)
    result = {
        "scope": "exposed Monkey cut; fixed-correspondence quadratic proxy; no rendering",
        "candidateCard": str(CARD.relative_to(ROOT)),
        "inputs": {
            "sourceObj": str(OBJ.relative_to(ROOT)),
            "sourceObjSha256": sha256(OBJ),
            "cutGraph": str(GRAPH.relative_to(ROOT)),
            "cutGraphSha256": sha256(GRAPH),
            "cutMmb": str(MMB.relative_to(ROOT)),
            "cutMmbSha256": sha256(MMB),
            "selectedPly": str(SELECTED.relative_to(ROOT)),
            "selectedPlySha256": sha256(SELECTED),
            "cardSha256": sha256(CARD),
            "scriptSha256": sha256(Path(__file__)),
        },
        "platform": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "system": platform.platform(),
        },
        "fixture": {
            "sourceVertices": int(len(source_positions)),
            "sourceFaces": int(len(source_faces)),
            "selectedNodes": int(len(cut["selectedNodes"])),
            "cutVertices": int(len(original_positions)),
            "cutFaces": int(len(cut["faces"])),
            "canonicalPositionGroups": int(len(cut["positions"])),
            "externalBoundaryVertices": int(len(cut["externalVertices"])),
            "freeSeamVertices": int(len(seam_solution["seamVertices"])),
            "seamMatrixNonzeros": seam_solution["nonzeros"],
            "directMatrixNonzeros": direct_solution["nonzeros"],
            "sourceSampleCount": int(len(source_faces)),
            "sourceSampleDivergenceFromPly": float(distance.max()),
        },
        "quadratic": {
            "energy": "bidirectional fixed source-face/cut-face plane distance plus per-node edge-vector preservation",
            "edgeRelative": args.edge_relative,
            "edgeWeight": edge_weight,
            "regularizationRelative": reg_relative,
            "regularization": reg,
            "baseDiagonal": base_diagonal,
            "dataSampleCount": int(
                len(source_faces) + len(cut["faces"])),
        },
        "algorithms": {
            "original": {
                "energy": total_energy(solved_nodes, original_positions),
                "surface": original_surface,
                "guards": guard_metrics(original_positions, original_positions,
                                        cut["faces"], diagonal),
            },
            "interiorOnly": {
                "energy": interior_energy,
                "surface": interior_surface,
                "guards": interior_guards,
            },
            "seamRelaxed": {
                "energy": seam_energy,
                "surface": seam_surface,
                "guards": seam_guards,
            },
            "directGlobal": {
                "energy": direct_energy,
                "surface": direct_surface,
                "guards": direct_guards,
            },
        },
        "algebra": {
            "seamVsDirectMaxPositionDelta": seam_position_delta,
            "seamVsDirectRelativePositionError": algebra_position_error,
            "seamVsDirectRelativeEnergyError": algebra_energy_error,
            "directSolveResidualMax": direct_solution["residualMax"],
            "equivalent": algebra_ok,
        },
        "gate": {
            "primaryMetric": "bidirectionalMean normalized by source bounding-box diagonal",
            "improvementOriginal": improvement_original,
            "improvementOverInterior": improvement_interior,
            "normalNoRegression": normal_no_regression,
            "guardsOk": guard_ok,
            "constraintsOk": constraints_ok,
            "algebraOk": algebra_ok,
            "pass": gate_pass,
            "decision": "pass_to_render_probe" if gate_pass else "close_mechanism",
        },
        "runtimeSeconds": time.perf_counter() - start,
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "receipt": str(args.output),
        "original": original_surface["bidirectionalMean"],
        "interiorOnly": interior_surface["bidirectionalMean"],
        "seamRelaxed": seam_surface["bidirectionalMean"],
        "directGlobal": direct_surface["bidirectionalMean"],
        "improvementOriginal": improvement_original,
        "improvementOverInterior": improvement_interior,
        "algebraEquivalent": algebra_ok,
        "pass": gate_pass,
        "runtimeSeconds": result["runtimeSeconds"],
    }, indent=2))


if __name__ == "__main__":
    main()
