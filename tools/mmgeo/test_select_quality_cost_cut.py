#!/usr/bin/env python3
"""Small invariant test for the scalar and worst-view selector modes."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/mmgeo/select_quality_cost_cut.py"


class SelectorSmokeTest(unittest.TestCase):
    def run_selector(self, graph, quality, costs, *extra):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            graph_path = folder / "graph.json"
            quality_path = folder / "quality.json"
            costs_path = folder / "costs.json"
            output_path = folder / "result.json"
            for path, payload in ((graph_path, graph), (quality_path, quality),
                                  (costs_path, costs)):
                path.write_text(json.dumps(payload), encoding="utf-8")
            command = [sys.executable, str(SCRIPT), str(graph_path),
                       "--quality-json", str(quality_path), "--cost-json", str(costs_path),
                       "--output", str(output_path), *extra]
            completed = subprocess.run(command, capture_output=True, text=True)
            if completed.returncode:
                self.fail(f"selector failed: {completed.stderr}\n{completed.stdout}")
            return json.loads(output_path.read_text(encoding="utf-8"))

    def test_worst_view_floor_rejects_a_bad_average(self):
        graph = {
            "roots": [0], "selectedNodes": [1, 2],
            "dag": [
                {"id": 0, "parent": 4294967295, "children": [1, 2], "tri": 2},
                {"id": 1, "parent": 0, "children": [], "tri": 2},
                {"id": 2, "parent": 0, "children": [], "tri": 2},
            ],
        }
        quality = {
            "views": {
                "front": {"0": 2.0, "1": 0.2, "2": 0.2},
                "grazing": {"0": 5.0, "1": 0.2, "2": 0.2},
            },
            "floors": {"front": 3.0, "grazing": 1.0},
        }
        result = self.run_selector(graph, quality, {"0": 2, "1": 1, "2": 1})
        self.assertEqual(result["selectionMode"], "worst-view hard floor")
        self.assertEqual(result["selected"]["selectedNodes"], [1, 2])
        self.assertEqual(result["selected"]["cost"], 2.0)
        self.assertEqual(result["storedQuality"], {"front": 0.2, "grazing": 0.2})
        self.assertEqual(result["selectedQuality"], {"front": 0.2, "grazing": 0.2})

    def test_scalar_mode_remains_compatible(self):
        graph = {
            "roots": [0], "selectedNodes": [0],
            "dag": [
                {"id": 0, "parent": 4294967295, "children": [1], "tri": 1},
                {"id": 1, "parent": 0, "children": [], "tri": 3},
            ],
        }
        result = self.run_selector(graph, {"0": 1.0, "1": 5.0}, {"0": 1, "1": 3})
        self.assertEqual(result["selectionMode"], "scalar ceiling")
        self.assertEqual(result["selected"]["selectedNodes"], [0])


if __name__ == "__main__":
    unittest.main()
