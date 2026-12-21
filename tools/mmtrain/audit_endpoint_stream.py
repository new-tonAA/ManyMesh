"""Independent standard-library audit of the Monkey trace and its reachable budgets."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path


OUT = Path(__file__).resolve().parents[2] / "out"


def require(value, label):
    if not value:
        raise ValueError(label)


def canonical(face):
    a, b, c = face
    return min(face, (b, c, a), (c, a, b))


def source_faces():
    obj = OUT / "cvr-dp-monkey-20261214/monkey-positions.obj"
    require(sha256(obj.read_bytes()).hexdigest() ==
            "557e40c4c16e0f716e3df70f80f9b83ba50668d0344b10a0bc8d6a2246ade84a", "OBJ")
    ids, faces = {}, []
    for line in obj.read_text().splitlines():
        if line.startswith("f "):
            poly = [ids.setdefault(int(x.split("/")[0]), len(ids)) for x in line.split()[1:]]
            faces.extend((poly[0], u, v) for u, v in zip(poly[1:], poly[2:]))
    require(len(ids) == 7958 and len(faces) == 15744, "source size")
    return set(map(canonical, faces))


def decode(data):
    cursor = 0

    def read(n):
        nonlocal cursor
        start = cursor
        cursor += n
        require(cursor <= len(data)*8, "short stream")
        word = int.from_bytes(data[start//8:(cursor+7)//8], "little")
        return (word >> (start % 8)) & ((1 << n)-1)

    size, count = read(16), read(16)
    active = {i: tuple(read(13) for _ in range(3)) for i in range(size)}
    coarse = set(active.values())
    next_id = size
    reverse = []
    for i in reversed(range(count)):
        stage = read(3)
        n, m, extra, degree = [read(8) for _ in range(4)]
        deps = [read(11) for _ in range(degree)]
        after = [active.pop(read(15)) for _ in range(n)]
        palette = sorted({u for f in after for u in f}) + [read(13) for _ in range(extra)]
        width = (len(palette)-1).bit_length()
        before = [tuple(palette[read(width)] for _ in range(3)) for _ in range(m)]
        require(n == len(set(after)) and m == len(set(before)) and 0 < n < m <= 128, "counts")
        active.update(enumerate(before, next_id))
        next_id += m
        reverse.append((stage, set(before), set(after), deps))
    require(len(data)*8-cursor < 8 and read(len(data)*8-cursor) == 0, "padding")
    return set(active.values()), coarse, reverse[::-1]


def presence(faces):
    return ({tuple(sorted(f)) for f in faces},
            {tuple(sorted(e)) for a, b, c in faces for e in ((a, b), (b, c), (c, a))},
            {v for f in faces for v in f})


def check_dependencies(events):
    ancestors, last = [], {}
    for i, (stage, a, b, deps) in enumerate(events):
        chain = set(deps)
        for p in deps:
            require(0 <= p < i and events[p][0] < stage, "precedence")
            chain.update(ancestors[p])
        ancestors.append(chain)
        for dimension, (old, new) in enumerate(zip(presence(a), presence(b))):
            for key in old ^ new:
                tag = (dimension, key)
                if tag in last:
                    require(last[tag] in chain, "missing lifetime dependency")
                last[tag] = i
    return sum(map(len, ancestors)), max(map(len, ancestors))+1


def obstruction(faces):
    directed = Counter()
    links = defaultdict(dict)
    for a, b, c in faces:
        for v, x, y in ((a, b, c), (b, c, a), (c, a, b)):
            directed[v, x] += 1
            links[v][x] = y
    if max(directed.values()) != 1:
        return "edge"
    require(all((b, a) in directed for a, b in directed), "open witness")
    for link in links.values():
        start = v = next(iter(link))
        seen = set()
        while v not in seen:
            seen.add(v)
            v = link[v]
        if v != start or len(seen) != len(link):
            return "vertex"
    return "valid"


def examples():
    # Upper pyramid with a subdivided base. Release edge 1-3 before its reuse.
    top = {(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)}
    bottom = {(1, 3, 5), (3, 2, 5), (2, 1, 5), (1, 4, 6), (4, 3, 6), (3, 1, 6)}
    edge = (top | bottom, {(1, 3, 5), (3, 1, 6)}, {(5, 1, 6), (6, 3, 5)},
            {(0, 1, 2), (0, 2, 3)}, {(0, 1, 3), (1, 2, 3)})
    # Stellar center 6 goes between disjoint triangles of an octahedron.
    octa = top | {(5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)}
    old = {(0, 1, 6), (1, 2, 6), (2, 0, 6)}
    vertex = ((octa-{(0, 1, 2)}) | old, old, {(0, 1, 2)}, {(5, 4, 3)},
              {(5, 4, 6), (4, 3, 6), (3, 5, 6)})
    for label, (mesh, a, b, c, d) in (("edge", edge), ("vertex", vertex)):
        require(presence(a | b)[0].isdisjoint(presence(c | d)[0]), "face overlap")
        overlap = [(x ^ y) & (u ^ v) for x, y, u, v in
                   zip(presence(a), presence(b), presence(c), presence(d))]
        require([len(s) for s in overlap] == ([0, 1, 0] if label == "edge" else [0, 0, 1]),
                "witness lifetime")
        states = [mesh, (mesh-a) | b, (mesh-c) | d, (mesh-a-c) | b | d]
        require([obstruction(s) for s in states] == ["valid", "valid", label, "valid"], label)
        print(label, "witness verified")


def main():
    examples()
    record = json.loads((OUT/"endpoint-monotone-20261221.json").read_text())
    data = (OUT/"endpoint-monotone-20261221.bin").read_bytes()
    require(sha256(data).hexdigest() == record["binary"], "hash")
    source, coarse, events = decode(data)
    require(source == source_faces(), "source")
    require(check_dependencies(events) == (10089, 78), "order")
    snapshots = json.loads((OUT/"endpoint-refinement-20261221.json").read_text())["levels"]
    current = source.copy()
    reachable = {len(current)}
    for stage, k in enumerate(record["path"][1:]):
        start = len(current)
        sums = 1
        for s, a, b, deps in events:
            if s != stage:
                continue
            require(a <= current and b.isdisjoint(current), "replay")
            current.difference_update(a)
            current.update(b)
            sums |= sums << (len(a)-len(b))
        raw = iter(snapshots[k-1]["indices"])
        target = {canonical(f) for f in zip(raw, raw, raw, strict=True)}
        require(current == target and len(current) == 15744-492*k, "snapshot")
        reachable.update(start-w for w in range(sums.bit_length()) if sums >> w & 1)
        print(stage, start, len(current), sums.bit_count())
    require(coarse == current, "coarse")
    print("reachable", len(reachable), "missing even", len(set(range(7872, 15745, 2))-reachable))


if __name__ == "__main__":
    main()
