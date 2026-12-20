"""A single face-indexed stream minimizing expected references at all block widths."""
from collections import deque


def links(faces):
    last = {}
    edges = []
    for i, tri in enumerate(faces):
        for j, position in enumerate(tri):
            node = 3*i+j
            if position in last:
                old = last[position]
                edges.append((i-old//3, old, node))
            last[position] = node
    return sorted(edges)


class Components:
    def __init__(self, n):
        self.parent = list(range(n))
        self.count = [1]*n
        self.owner = [-1]*n
        self.locked = [False]*n
        self.scans = 0

    def find(self, x):
        p = self.parent
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    def free_one(self, a, b):
        # An alternating path to an unused chain can start at either owner.
        todo = deque(x for x in (a, b) if not self.locked[x])
        previous = dict.fromkeys(todo)
        while todo:
            current = todo.popleft()
            self.scans += 1
            f = self.owner[current]
            for i in range(3*f, 3*f+3):
                target = self.find(i)
                if self.locked[target] or target in previous:
                    continue
                previous[target] = current
                if self.owner[target] == -1:
                    while previous[target] is not None:
                        self.owner[target] = self.owner[previous[target]]
                        target = previous[target]
                    self.owner[target] = -1
                    return True
                todo.append(target)
        # The reached owners only see reached or previously saturated
        # components. No future merge can introduce a new choice for them.
        for x in previous:
            self.locked[x] = True
        return False

    def merge(self, left, right):
        a, b = self.find(left), self.find(right)
        if a == b:
            return False
        if self.owner[a] >= 0 and self.owner[b] >= 0 and not self.free_one(a, b):
            return False
        if self.count[a] < self.count[b]:
            a, b = b, a
        self.parent[b] = a
        self.count[a] += self.count[b]
        self.owner[a] = max(self.owner[a], self.owner[b])
        self.locked[a] |= self.locked[b]
        return True


def generate(faces, seed):
    n = len(faces)
    parts = Components(3*n)
    for i, tri in enumerate(faces):
        parts.owner[3*i+tri.index(seed[i])] = i
    gaps = [d for d, a, b in links(faces) if parts.merge(a, b)]
    remap = [None]*n
    slots = []
    for i, tri in enumerate(faces):
        ids = []
        for j, pos in enumerate(tri):
            x = parts.find(3*i+j)
            tag = parts.owner[x]
            if tag == -1:
                tag = len(remap)
                remap.append(pos)
                parts.owner[x] = tag
            else:
                remap[tag] = pos
            ids.append(tag)
        k = ids.index(i)
        slots.append(ids[k:]+ids[:k])
    return slots, remap, gaps, parts.scans


def numerator(slots, width):
    """Sum of distinct references over all width offsets."""
    last = {}
    total = 0
    for i, tri in enumerate(slots):
        for x in tri:
            total += min(width, i-last[x]) if x in last else width
            last[x] = i
    return total
