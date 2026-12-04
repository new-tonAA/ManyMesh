# Boundary-aware rejected-group retry screen (2026-12-04)

## Decision

Close `--boundary-aware-retry` as a research control. It changes how a
rejected parent group is split, but at the frozen target cuts it produced the
same selected geometry and draw count as the existing longest-axis retry on
both development assets. There is therefore no new quality--cost point to
carry forward, and no hardware timing claim is made.

This is a negative result, not a SIGGRAPH method. The switch remains available
for audit and is off by default; it does not change the `.mmb` format or the
production renderer API.

## Mechanism

The normal retry sorts members along each of the three axes and cuts at every
non-empty position. For each candidate it counts canonical vertices shared by
the two halves, then uses base-triangle imbalance and a deterministic axis/cut
tie-break. The selected split minimizes cross-half shared vertices first. The
intent is to avoid turning a failed parent merge into two groups whose locked
boundaries prevent useful simplification. The existing strict topology,
boundary, attribute, and crack-free checks are unchanged.

The policy is enabled only with:

```text
mmgeo ... --boundary-aware-retry 1
```

## Frozen screen

The same inputs and target used by the preceding quality--cost grouping
screen were retained: Poly Haven `chinese_armchair` and `bronze_ray_statue`,
the checked-in geometry receipts, DAG mode, `levels=10`, `ratio=0.55`,
`target-ratio-cut=0.55`, `cluster-verts=128`, `cluster-tris=128`,
`dag-group=8`, and `tier=balanced`. The baseline is the existing ManyMesh
selector output at the same target, not a newly selected budget.

| Asset | Baseline selected faces / draws | Retry selected faces / draws | Normalized selected PLY | Decision |
| --- | ---: | ---: | --- | --- |
| chinese_armchair | 1,337 / 33 | 1,337 / 33 | `FA59D8D9D504A4F485270728585DACC88779E4A5708CDE5A68DBA34D6C8CD6C8` (identical) | no new cut |
| bronze_ray_statue | 922 / 6 | 922 / 6 | `0369E13AE8136B0FFF6489C86ACB346BCE0613EA82E24940662FE43F0888720E` (identical) | no new cut |

The retry graph itself is allowed to differ: bronze produced 50 nodes over 7
levels, but its selected cut still matched the baseline. To make the draw
comparison explicit, `export_selected_node_chunks.py` exported one PLY per
selected node. Both baseline and retry had 33 chunks for armchair and 6 for
bronze, with the face counts in the table above. A graph-only difference is
not a performance result.

## Reproduction

Build and run the research switch in WSL (the Windows executable is not run
under Smart App Control):

```sh
cmake --build /root/ManyMesh-build --target mmgeo test_manymesh --parallel 2
mmgeo <asset>/geometry.obj --out <out> --mode dag --levels 10 \
  --ratio 0.55 --target-ratio-cut 0.55 --cluster-verts 128 \
  --cluster-tris 128 --dag-group 8 --tier balanced \
  --boundary-aware-retry 1 --dump-format ply --write-dag 1 --write-json 1
python tools/mmgeo/export_selected_node_chunks.py \
  --graph <out>/lod_graph.json --mmb <out>/selected.mmb \
  --source-obj <asset>/geometry.obj --output-dir <out>/chunks
```

Receipts from the frozen run:

- armchair graph: `0A2CA78518A91076A45C5E613A792FB7C8B98C6084D5B99A19344600C330D63C`
- armchair selected MMB: `92B043FB8C9C4441EDE4D5E2EDF1D78AC0AF6A89DA66833D684440EE4BD4C441`
- bronze graph: `F0B2BD686D20BF64F5CA70CC0D6844CC220678BCBD4C44758C1E1A1C8C58E5C5`
- bronze selected MMB: `E1E5220E2C9509E0D1859336137342C5A0C6BB402A355D9786357AA2E1009454`
- chunk-export helper: `F30846985846BAD1861A3731DD3F3CF1473D7B7B38D9B171ADEFB53611A1F751`

## Verification boundary

The focused legality test passed after the implementation. The final WSL
suite is required before commit. This screen is off-device and does not measure
complete frame time, power, LPIPS/FLIP, or mobile hardware. Since the selected
geometry is byte-for-byte identical after normal recomputation, rerunning the
desktop raster timing would only repeat the baseline and cannot turn this
control into a win.
