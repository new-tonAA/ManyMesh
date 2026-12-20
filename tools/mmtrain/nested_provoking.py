"""Simultaneous minimum record counts for nested flat-attribute draw batches."""
from collections import Counter, defaultdict, deque


SIZES = (8, 16, 32, 64, 128, 256)


def groups(n, sizes=SIZES):
    for size in sizes:
        for i in range(0, n, size):
            yield i, min(i+size, n)
    yield 0, n


def augment(faces, owners, lo, hi):
    """Grow position coverage without reducing coverage of any subbatch."""
    adj = defaultdict(list)
    for i in range(lo, hi):
        for x in faces[i]:
            adj[x].append(i)
    count = Counter(owners[lo:hi])
    steps = 0
    while len(count) < min(len(adj), hi-lo):
        queue = deque(x for x in adj if x not in count)
        previous = dict.fromkeys(queue)
        terminal = None
        while queue and terminal is None:
            x = queue.popleft()
            for i in adj[x]:
                y = owners[i]
                if y in previous:
                    continue
                previous[y] = i, x
                if count[y] > 1:
                    terminal = y
                    break
                queue.append(y)
        if terminal is None:
            break
        count[terminal] -= 1
        while previous[terminal] is not None:
            i, terminal = previous[terminal]
            owners[i] = terminal
        count[terminal] = 1
        steps += 1
    return steps


def optimize(faces, seed, batches):
    owners = list(seed)
    steps = sum(augment(faces, owners, lo, hi) for lo, hi in batches)
    return owners, steps


def route(faces, owners, batches):
    """Use an owner in the smallest containing batch whenever possible."""
    remap = list(owners)
    slots = [[i, None, None] for i in range(len(faces))]
    pending = set(range(len(faces)))
    for lo, hi in batches:
        first = {}
        for i in range(lo, hi):
            first.setdefault(owners[i], i)
        for i in range(lo, hi):
            if i not in pending:
                continue
            face = faces[i]
            k = face.index(owners[i])
            for j in (1, 2):
                if slots[i][j] is None:
                    slots[i][j] = first.get(face[(k+j) % 3])
            if None not in slots[i]:
                pending.remove(i)
    extra = {}
    for i in sorted(pending):
        face = faces[i]
        k = face.index(owners[i])
        for j in (1, 2):
            if slots[i][j] is None:
                x = face[(k+j) % 3]
                if x not in extra:
                    extra[x] = len(remap)
                    remap.append(x)
                slots[i][j] = extra[x]
    return slots, remap


def assignment(faces, seed, mode, sizes=SIZES):
    batches = list(groups(len(faces), sizes))
    if mode == "global":
        batches = batches[-1:]
    if mode == "routing":
        owners, steps = seed, 0
    elif mode in ("global", "nested"):
        owners, steps = optimize(faces, seed, batches)
    else:
        raise ValueError("unknown policy")
    slots, remap = route(faces, owners, batches)
    return slots, remap, steps
