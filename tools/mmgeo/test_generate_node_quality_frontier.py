#!/usr/bin/env python3
"""Unit tests for legal per-node frontier construction."""

import unittest

from generate_node_quality_frontier import cut_containing, validate_cut


def graph_fixture():
    # Two roots: 0 -> {2, 3}, and 1 -> {4, 5}.  The stored cut chooses the
    # leaves, so every replacement can be checked without geometry or MMB data.
    nodes = {
        0: {"id": 0, "parent": 0xFFFFFFFF, "children": [2, 3]},
        1: {"id": 1, "parent": 0xFFFFFFFF, "children": [4, 5]},
        2: {"id": 2, "parent": 0, "children": []},
        3: {"id": 3, "parent": 0, "children": []},
        4: {"id": 4, "parent": 1, "children": []},
        5: {"id": 5, "parent": 1, "children": []},
    }
    return nodes, [0, 1], {2, 3, 4, 5}


class FrontierTests(unittest.TestCase):
    def test_refines_to_leaf_and_keeps_sibling(self):
        nodes, roots, stored = graph_fixture()
        self.assertEqual(cut_containing(2, stored, nodes, roots), stored)

    def test_coarsens_one_root_only(self):
        nodes, roots, stored = graph_fixture()
        result = cut_containing(0, stored, nodes, roots)
        self.assertEqual(result, {0, 4, 5})
        validate_cut(result, nodes, roots)

    def test_rejects_ancestor_descendant_pair(self):
        nodes, roots, stored = graph_fixture()
        with self.assertRaises(ValueError):
            validate_cut({0, 2, 4, 5}, nodes, roots)


if __name__ == "__main__":
    unittest.main()
