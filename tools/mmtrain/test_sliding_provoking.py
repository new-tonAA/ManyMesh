"""Compare with arbitrary, potentially noncontiguous record references."""
from bisect import bisect_right
from itertools import combinations, product
import random
import unittest

from screen_sliding_provoking import check, direct, expected_rank, generate, numerator


def brute(faces):
    # Enumerate all owners and all legal routes. More extra records for
    # one position can only increase distinct counts, so merge extras.
    n = len(faces)
    best = [3*n*w for w in range(1, n+2)]
    count = 0
    for owners in product(*faces):
        choices = []
        for i, t in enumerate(faces):
            for x in t:
                if x == owners[i]:
                    choices.append([i])
                else:
                    choices.append([j for j, y in enumerate(owners) if x == y] or [n+x])
        for assignment in product(*choices):
            count += 1
            for k in range(n+1):
                w = k+1
                cost = 0
                for start in range(1-w, n):
                    cost += len(set(assignment[3*max(0, start):3*(start+w)]))
                best[k] = min(best[k], cost)
    return best, count


class SlidingTest(unittest.TestCase):
    def test_optimum(self):
        triangles = list(combinations(range(4), 3))
        count = 0
        for config in product(triangles, repeat=4):
            faces = list(map(list, config))
            best, tested = brute(faces)
            count += tested
            slots, table, gaps, _ = generate(faces, [f[0] for f in faces])
            check(faces, slots, table)
            for w, value in enumerate(best, 1):
                self.assertEqual(value, numerator(slots, w))
                self.assertEqual(value, direct(slots, w))
            for d in set(gaps):
                self.assertEqual(bisect_right(gaps, d), expected_rank(faces, d))
        print("exhaustive streams", count)

    def test_rank(self):
        rng = random.Random(20261220)
        count = 0
        for _ in range(100):
            n = rng.randint(2, 60)
            positions = rng.randint(3, 2*n+3)
            faces = [rng.sample(range(positions), 3) for _ in range(n)]
            slots, table, gaps, _ = generate(faces, [rng.choice(t) for t in faces])
            check(faces, slots, table)
            for d in range(1, n+1):
                self.assertEqual(bisect_right(gaps, d), expected_rank(faces, d))
                self.assertEqual(direct(slots, d), numerator(slots, d))
                count += 1
        print("random thresholds", count)


if __name__ == "__main__":
    unittest.main()
