# Fixed-tree cut optimum recheck

This is a development recheck for the single active direction in
`MANYMESH_NEXT_EXPERIMENT_GATE.md`. It is not an image-quality result or a
SIGGRAPH contribution claim.

## Result

The saved `pirate-g8` hierarchy was checked at its stored 2,756-triangle
budget. The analyzer enumerated all **99** distinct projected-error thresholds
and found an exact minimax cut of **2,756 triangles**, with worst projected
error **12.415384 px**. The stored selection has the same 44 nodes, triangle
count, and worst error; `matchesExactTreeOptimum` is `true`.

This closes the cheapest proxy-only variant of the proposed controller for
this hierarchy: changing only the threshold cannot improve the stored cut.
It does not close a controller that uses measured FLIP, silhouette error,
SSIM, or complete hardware cost. Those measurements remain the required next
experiment, with unmodified meshoptimizer v1.3 as the comparator.

## Scope and limitations

- The objective is the hierarchy's stored accumulated geometric error projected
  through an auto-framed 1920x1080, 45-degree camera proxy.
- The enumeration cannot introduce parent patches, new hierarchy edges, or
  image-aware geometry absent from the saved graph.
- It does not model view-frustum culling, tile binning counters, CPU selection,
  bytes, complete frame time, FLIP, SSIM, or silhouette quality.
- The asset is a development control. No held-out or mobile conclusion follows.

## Reproduction

From the repository root:

```powershell
python tools/mmgeo/analyze_tree_cut_optimum.py `
  out/target-budget-oracle-20261116/pirate-g8/lod_graph.json `
  --mesh out/codex-siggraph-homepage/third_party/meshoptimizer/demo/pirate.obj `
  --output out/target-budget-oracle-20261116/pirate-g8/tree_cut_optimum.json
```

The recheck used these SHA-256 inputs and output:

| Artifact | SHA-256 |
|---|---|
| Analyzer | `c3b3fdb78ba30b07b5315706a0039a36a84fe8d09c876f71f3e414c4801b5e36` |
| LOD graph | `e5757b9451f95bfa6da3ee0b3fe4c4979b0e873792859776744ec4171be26b66` |
| Pirate mesh | `cf11ea6f1fad6688123fbb80c5ca39ad5e48908cfa53d68e09a3f03f53c524a1` |
| Recheck JSON | `572e754b8f1e8dfce20a8383c9749c056c2359232e464ecca1f84889cd531e90` |

