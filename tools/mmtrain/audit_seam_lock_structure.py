"""Exact seam-lock structure of the frozen Monkey hierarchy and its 7,872-face cut."""
import collections
import json
import struct
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_refinement_support import require, sha256

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "out"
GRAPH = OUT / "cvr-dp-monkey-20261214/position-default/lod_graph.json"
MMB = OUT / "cvr-dp-monkey-20261214/position-default/lod_graph.mmb"
SPEC = HERE / "SEAM_LOCK_ISOPERIMETRY_PROTOCOL_20261227.md"
RESULT = OUT / "seam-lock-structure-20261227.json"


def read_mmb_node_indices(path):
    blob = path.read_bytes()
    at = 0

    def u32():
        nonlocal at
        value = struct.unpack_from("<I", blob, at)[0]
        at += 4
        return value

    magic, version, node_count, root_count, leaf_count, level_count = [u32() for _ in range(6)]
    at += 8
    if version >= 3:
        u32()
    require(magic == 0x474C4D4D and version == 7, "MMB header")
    at += root_count * 4 + leaf_count * 4
    generated_count = u32()
    at += generated_count * 40
    position_count = u32()
    at += position_count * 4
    offsets = np.frombuffer(blob, dtype="<u8", count=node_count + 1, offset=at)
    data = {}
    for node_id in range(node_count):
        cursor = int(offsets[node_id])
        level, parent, material, submesh, child_count, index_count = struct.unpack_from(
            "<6I", blob, cursor)
        cursor += 184
        children = struct.unpack_from(f"<{child_count}I", blob, cursor) if child_count else ()
        cursor += child_count * 4
        indices = np.frombuffer(blob, dtype="<u4", count=index_count, offset=cursor).astype(np.int64)
        require(len(indices) % 3 == 0, "non-triangle node")
        data[node_id] = dict(level=level, children=tuple(children),
                             triangles=indices.reshape(-1, 3).tolist())
    return data, dict(version=version, nodes=node_count, roots=root_count,
                      leaves=leaf_count, levels=level_count, generated=generated_count)


def node_structure(triangles):
    edges = collections.Counter()
    for a, b, c in triangles:
        for u, v in ((a, b), (b, c), (c, a)):
            edges[(min(u, v), max(u, v))] += 1
    require(all(k in (1, 2) for k in edges.values()), "node edge multiplicity")
    boundary = [e for e, k in edges.items() if k == 1]
    boundary_vertices = set(v for e in boundary for v in e)
    vertices = set(v for t in triangles for v in t)
    faces, edges_n, verts_n = len(triangles), len(edges), len(vertices)
    return dict(faces=faces, edges=edges_n, vertices=verts_n,
                boundaryEdges=len(boundary), boundaryVertices=len(boundary_vertices),
                interiorVertices=len(vertices - boundary_vertices),
                chi=verts_n - edges_n + faces, boundary=boundary)


def union_edges(triangles):
    edges = collections.Counter()
    for a, b, c in triangles:
        for u, v in ((a, b), (b, c), (c, a)):
            edges[(min(u, v), max(u, v))] += 1
    return edges


def partition_stats(node_ids, mmb):
    boundary_owner = collections.defaultdict(list)
    total_boundary = 0
    triangles = []
    for nid in node_ids:
        tri = mmb[nid]["triangles"]
        s = node_structure(tri)
        total_boundary += s["boundaryEdges"]
        for e in s["boundary"]:
            boundary_owner[e].append(nid)
        triangles.extend((nid, tuple(t)) for t in tri)
    external = [e for e, owners in boundary_owner.items() if len(owners) == 1]
    shared = [e for e, owners in boundary_owner.items() if len(owners) == 2]
    bad = [e for e, owners in boundary_owner.items() if len(owners) > 2]
    require(not bad, "boundary edge shared by more than two nodes")
    shared_vertices = set(v for e in shared for v in e) if shared else set()
    external_vertices = set(v for e in external for v in e) if external else set()
    faces = [t for _, t in triangles]
    require(len(set(faces)) == len(faces), "duplicate assembled face")
    vertices = set(v for t in faces for v in t)
    all_edges = union_edges(faces)
    require(all(k in (1, 2) for k in all_edges.values()), "assembled edge multiplicity")
    loops = 0
    boundary_graph = collections.defaultdict(set)
    for u, v in external:
        boundary_graph[u].add(v)
        boundary_graph[v].add(u)
    seen = set()
    for start in boundary_graph:
        if start in seen:
            continue
        loops += 1
        stack = [start]
        seen.add(start)
        while stack:
            for nxt in boundary_graph[stack.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
    chi = len(vertices) - len(all_edges) + len(faces)
    return dict(nodes=len(node_ids), faces=len(faces), uniqueFaces=len(set(faces)),
                vertices=len(vertices), edges=len(all_edges), chi=chi, externalBoundaryLoops=loops,
                sumNodeBoundaryEdges=total_boundary,
                externalBoundaryEdges=len(external), internalSharedEdges=len(shared),
                sharedEdgeVertices=len(shared_vertices), externalBoundaryVertices=len(external_vertices),
                lockedVertexUnion=len(shared_vertices | external_vertices),
                lockedFraction=len(shared_vertices | external_vertices) / len(vertices),
                boundaryIncidenceHistogram=dict(sorted(collections.Counter(
                    len(o) for o in boundary_owner.values()).items())))


def main():
    start = perf_counter()
    require(not RESULT.exists(), "create-only receipt")
    doc = json.loads(GRAPH.read_text())
    nodes = doc["dag"]
    mmb, header = read_mmb_node_indices(MMB)
    require(len(mmb) == len(nodes) == header["nodes"], "node count")
    require(len(doc["selectedNodes"]) == 79 and len(doc["leaves"]) == 124, "frozen cut")
    levels = {}
    all_slack = []
    all_c = []
    chi_histogram = collections.Counter()
    for node_id, node in enumerate(nodes):
        tri = mmb[node_id]["triangles"]
        s = node_structure(tri)
        require(len(tri) == node["tri"], "json tri count")
        require(s["boundaryEdges"] == node["boundaryEdges"], "json boundary count")
        euler = 2 * s["interiorVertices"] + 2 * s["boundaryVertices"] - \
            s["boundaryEdges"] - 2 * s["chi"]
        require(euler == s["faces"], "general Euler identity")
        require(s["faces"] >= s["boundaryEdges"] - 2, "face-boundary floor")
        all_slack.append(s["faces"] - (s["boundaryEdges"] - 2))
        all_c.append(s["boundaryEdges"] / np.sqrt(s["faces"]))
        chi_histogram[s["chi"]] += 1
        levels.setdefault(str(node["level"]), []).append(s)
    cut = partition_stats(doc["selectedNodes"], mmb)
    leaves = partition_stats(doc["leaves"], mmb)
    require(cut["faces"] == doc["selectedTriangles"] == 7872, "cut face count")
    require(cut["sumNodeBoundaryEdges"] == sum(
        nodes[i]["boundaryEdges"] for i in doc["selectedNodes"]), "cut boundary sum")
    require(leaves["sumNodeBoundaryEdges"] == sum(
        nodes[i]["boundaryEdges"] for i in doc["leaves"]), "leaf boundary sum")
    require(cut["externalBoundaryEdges"] == leaves["externalBoundaryEdges"] == 168, "outer boundary")
    multiplicity = collections.Counter()
    for nid in doc["selectedNodes"]:
        for v in set(v for t in mmb[nid]["triangles"] for v in t):
            multiplicity[v] += 1
    cut["nodeMultiplicityHistogram"] = dict(sorted(collections.Counter(multiplicity.values()).items()))
    require(multiplicity and len(multiplicity) == cut["vertices"], "cut vertices")
    level_rows = {}
    for level, rows in sorted(levels.items(), key=lambda kv: int(kv[0])):
        level_rows[level] = dict(
            nodes=len(rows), minSlack=min(r["faces"] - (r["boundaryEdges"] - 2) for r in rows),
            medianC=float(np.median([r["boundaryEdges"] / np.sqrt(r["faces"]) for r in rows])),
            minC=float(np.min([r["boundaryEdges"] / np.sqrt(r["faces"]) for r in rows])))
    require(len(all_slack) == 417, "node total")
    report = dict(
        graph=sha256(GRAPH), mmb=sha256(MMB), protocol=sha256(SPEC), script=sha256(Path(__file__)),
        header=header, totalNodes=len(nodes), minSlackAllNodes=int(min(all_slack)),
        chiHistogram=dict(sorted(chi_histogram.items())),
        medianCAllNodes=float(np.median(all_c)), minCAllNodes=float(np.min(all_c)),
        levels=level_rows, selectedCut=cut, leafPartition=leaves,
        selectedLevelCounts=dict(sorted(collections.Counter(
            str(nodes[i]["level"]) for i in doc["selectedNodes"]).items())),
        seconds=perf_counter() - start, python=sys.version, numpy=np.__version__,
        psutil=psutil.__version__)
    with RESULT.open("x") as stream:
        json.dump(report, stream, allow_nan=False)
    print(json.dumps(dict(cut=cut, leaves=leaves, minSlack=min(all_slack),
                          medianC=report["medianCAllNodes"]), indent=1))


if __name__ == "__main__":
    main()
