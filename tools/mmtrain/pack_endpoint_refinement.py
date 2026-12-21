"""Group non-reducing events within stages and serialize a reverse stream."""
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_endpoint_fans as fan
from probe_endpoint_fans import base, require, sha256

SPEC = base.HERE / "ENDPOINT_MONOTONE_PROTOCOL_20261221.md"
RESULT = base.OUT / "endpoint-monotone-20261221.json"
BINARY = base.OUT / "endpoint-monotone-20261221.bin"
ENCODER = base.MODULE.with_name("meshopt_encoder.js")


def merge(trace, pos):
    events = trace["events"]
    savings = [len(a)-len(b) for s, a, b in events]
    vertices = [set(v for f in a for v in f) for s, a, b in events]
    centers = [pos[sorted(v)].mean(axis=0) for v in vertices]
    free = {i for i, d in enumerate(savings) if d > 0}
    groups = {i: [i] for i in free}
    for i in sorted(set(range(len(events))) - free, key=lambda j: (savings[j], j)):
        s, a, b = events[i]
        options = [(-len(vertices[i] & vertices[j]), float(np.sum((centers[i]-centers[j])**2)), j)
                   for j in free if events[j][0] == s and savings[j]+savings[i] > 0 and
                   len(events[j][1])+len(a) <= 128 and len(events[j][2])+len(b) <= 128]
        require(options, "no eligible partner")
        j = min(options)[2]
        groups[j].append(i)
        free.remove(j)
    groups = [groups[j] for j in sorted(groups)]
    mapping = {i: k for k, ids in enumerate(groups) for i in ids}
    require(len(mapping) == len(events), "missing group")
    merged, graph = [], []
    for k, ids in enumerate(groups):
        stage = events[ids[0]][0]
        left, right = [sorted(tuple(f) for i in ids for f in events[i][side]) for side in (1, 2)]
        require(0 < len(right) < len(left) <= 128, "quota")
        merged.append((stage, left, right))
        graph.append({mapping[p] for i in ids for p in trace["predecessors"][i]})
        require(all(p < k for p in graph[-1]), "back edge")
    return merged, fan.closure(graph)[1], groups


class Bits:
    def __init__(self, data=None):
        self.data = bytearray() if data is None else data
        self.offset = 0

    def put(self, value, width):
        require(0 <= value < (1 << width), "field overflow")
        for bit in range(width):
            if self.offset % 8 == 0:
                self.data.append(0)
            self.data[-1] |= ((value >> bit) & 1) << (self.offset % 8)
            self.offset += 1

    def get(self, width):
        value = 0
        for bit in range(width):
            value |= ((self.data[self.offset//8] >> (self.offset%8)) & 1) << bit
            self.offset += 1
        return value


def encode(mesh, events, pred):
    # Fixture layout. Handles are allocated in reverse update order.
    buf = Bits()
    buf.put(len(mesh), 16)
    buf.put(len(events), 16)
    active = {t: i for i, t in enumerate(sorted(mesh))}
    handle = len(active)
    for f in active:
        for v in f:
            buf.put(v, 13)
    for i in reversed(range(len(events))):
        stage, new, old = events[i]
        existing = {v for t in old for v in t}
        added = sorted({v for t in new for v in t} - existing)
        palette = sorted(existing) + added
        lookup = {v: j for j, v in enumerate(palette)}
        buf.put(stage, 3)
        for n in (len(old), len(new), len(added), len(pred[i])):
            buf.put(n, 8)
        for p in pred[i]:
            buf.put(p, 11)
        for t in old:
            buf.put(active.pop(t), 15)
        for v in added:
            buf.put(v, 13)
        width = (len(palette)-1).bit_length()
        for t in new:
            require(t not in active, "repeated face")
            active[t] = handle
            handle += 1
            for v in t:
                buf.put(lookup[v], width)
    return buf.data


def decode(data):
    buf = Bits(data)
    size, count = buf.get(16), buf.get(16)
    handles = [tuple(buf.get(13) for _ in range(3)) for _ in range(size)]
    active = set(range(size))
    mesh = set(handles)
    events, pred = [], []
    for i in reversed(range(count)):
        stage = buf.get(3)
        m, n, add, degree = [buf.get(8) for _ in range(4)]
        parents = [buf.get(11) for _ in range(degree)]
        require(all(p < i for p in parents), "dependency")
        pred.append(parents)
        old = []
        for _ in range(m):
            h = buf.get(15)
            active.remove(h)
            old.append(handles[h])
        palette = sorted({v for t in old for v in t}) + [buf.get(13) for _ in range(add)]
        width = (len(palette)-1).bit_length()
        new = [tuple(palette[buf.get(width)] for _ in range(3)) for _ in range(n)]
        active.update(range(len(handles), len(handles)+n))
        handles.extend(new)
        events.append((stage, new, old))
    require((buf.offset+7)//8 == len(data), "trailing data")
    return mesh, {handles[i] for i in active}, events[::-1], pred[::-1]


def encoded_sizes(lists):
    script = """
      import {pathToFileURL} from 'node:url';
      import {readFileSync} from 'node:fs';
      const {MeshoptEncoder:e}=await import(pathToFileURL(process.argv[1]).href);
      await e.ready;
      const inputs=JSON.parse(readFileSync(0,'utf8'));
      console.log(JSON.stringify(inputs.map(a =>
        e.encodeIndexBuffer(new Uint8Array(Uint16Array.from(a).buffer), a.length, 2).length)));
    """
    require(sha256(ENCODER) == "5142169ef1f7e3c8e7e8df0ebc622fc15c88411e92ed788b6a2b887d85f55fd7",
            "encoder identity")
    return json.loads(subprocess.check_output(["node", "--input-type=module", "-e", script, ENCODER],
                                              input=json.dumps(lists), text=True))


def main():
    start = perf_counter()
    require(not RESULT.exists() and not BINARY.exists(), "create-only receipt")
    prior, pos, rim, levels = fan.get_levels()
    trace = json.loads(fan.RESULT.read_text())
    require(trace["prior"] == sha256(base.RESULT) and trace["script"] == sha256(Path(fan.__file__)),
            "trace inputs")
    path = trace["best"]["16"][2]
    merged, pred, groups = merge(trace, pos)
    data = encode(levels[16], merged, pred)
    before, after, events, arcs = decode(data)
    require(before == levels[16] and after == levels[0] and merged == events and pred == arcs,
            "round trip")
    samples = fan.check(pos, rim, levels, path, events, arcs)
    _, source = base.load_obj_face_use_order(base.SOURCE)
    raw = [np.asarray(source).ravel().tolist()] + [prior["levels"][i-1]["indices"] for i in path[1:]]
    packed = encoded_sizes(raw)
    sizes = dict(stream=len(data), raw=[2*len(row) for row in raw], meshopt=packed,
                 sharedPositions=12*len(pos))
    stats = fan.closure(pred)[2]
    print(len(events), stats, sizes)
    with BINARY.open("xb") as stream:
        stream.write(data)
    base.save(RESULT, dict(protocol=sha256(SPEC), script=sha256(Path(__file__)),
                           trace=sha256(fan.RESULT), encoder=sha256(ENCODER), binary=sha256(BINARY),
                           groups=groups, path=path, sizes=sizes, samples=samples, stats=stats), start)


if __name__ == "__main__":
    main()
