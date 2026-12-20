"""Brute force small incidence families and test the single-stream lower bound."""
from itertools import combinations, product
import random
import unittest

from nested_provoking import optimize, route


class NestedTest(unittest.TestCase):
    def test_all(self):
        rng = random.Random(20261220)
        triangles = list(combinations(range(6), 3))
        total = 0
        for n in range(2, 8):
            for _ in range(40):
                faces = [list(rng.choice(triangles)) for i in range(n)]
                def tree(lo, hi):
                    if hi-lo == 1:
                        return [(lo, hi)]
                    k = rng.randrange(lo+1, hi)
                    return tree(lo, k)+tree(k, hi)+[(lo, hi)]
                nodes = tree(0, n)
                seed = [rng.choice(t) for t in faces]
                owners, _ = optimize(faces, seed, nodes)
                slots, remap = route(faces, owners, nodes)
                for lo, hi in nodes:
                    optimum = max(len(set(a)) for a in product(*faces[lo:hi]))
                    vertices = {x for t in faces[lo:hi] for x in t}
                    used = {x for t in slots[lo:hi] for x in t}
                    self.assertEqual(len(used), hi-lo+len(vertices)-optimum)
                    self.assertEqual(len(set(owners[lo:hi])), optimum)
                    total += 1
                for i, t in enumerate(faces):
                    actual = [remap[j] for j in slots[i]]
                    self.assertEqual(slots[i][0], i)
                    self.assertIn(actual, [t[k:]+t[:k] for k in range(3)])
        print("brute-force nodes", total)

    def test_nonlaminar_limit(self):
        # Four distinguishable faces on the same three positions. Each
        # pair could choose distinct owners but not all six pairs at once.
        for assignment in product(range(3), repeat=4):
            self.assertTrue(any(a == b for a, b in combinations(assignment, 2)))


if __name__ == "__main__":
    unittest.main()
