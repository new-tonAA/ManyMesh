"""Small independent checks for equal-label sharing and component rounding."""
from itertools import product
from random import Random
import unittest

from bound_flat_records import incidence, solve
from verify_flat_records import certify


def exhaustive(faces, labels):
    vertices = {x for f in faces for x in f}
    best = len(vertices)+len(faces)
    for owners in product(*faces):
        cost = len(set(zip(owners, labels)))+len(vertices.difference(owners))
        best = min(best, cost)
    return best


class FlatRecords(unittest.TestCase):
    def test_random(self):
        rng = Random(20261220)
        for _ in range(128):
            n = rng.randrange(3, 8)
            faces = [rng.sample(range(n), 3) for _ in range(rng.randrange(1, 8))]
            mapping = {v: i for i, v in enumerate(sorted({v for f in faces for v in f}))}
            faces = [[mapping[v] for v in f] for f in faces]
            labels = [rng.randrange(3) for _ in faces]
            keys, a = incidence(faces, labels)
            row = dict(solve(a, {}), positions=len(mapping), columns=len(keys))
            bound, _ = certify(faces, labels, row)
            optimum = exhaustive(faces, labels)
            self.assertLessEqual(bound, optimum)
            self.assertEqual(optimum, len(row["cover"]))

    def test_round_disjoint_charges(self):
        # Two independent triples of pairwise-intersecting faces. A positive
        # weight on a face can charge two faces per record, never all three.
        faces = [[x+i for x in f] for i in (0, 6)
                 for f in ((0, 1, 3), (1, 2, 4), (2, 0, 5))]
        labels = [0]*6
        row = dict(positions=12, columns=12, baselines={}, cover=list(range(12)),
                   weights=[0]*12+[1]*6, denom=2, lower=3)
        self.assertEqual(certify(faces, labels, row), (4, [3, 3]))
        row["weights"][12] = 2
        with self.assertRaisesRegex(ValueError, "dual overload"):
            certify(faces, labels, row)

    def test_zero_weight_connector(self):
        faces = [[0, 1, 2], [0, 2, 3]]
        labels = [0, 1]
        keys, a = incidence(faces, labels)
        row = dict(solve(a, {}), positions=4, columns=len(keys))
        row.update(weights=[0]*4+[1, 1], denom=2, lower=1)
        self.assertEqual(certify(faces, labels, row), (2, [1, 1]))
        row["cover"] = []
        with self.assertRaisesRegex(ValueError, "uncovered row"):
            certify(faces, labels, row)


if __name__ == "__main__":
    unittest.main()
