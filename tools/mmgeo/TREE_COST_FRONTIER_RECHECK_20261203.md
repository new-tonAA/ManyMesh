# Fixed-tree cost-frontier recheck

This is a development preflight for the sole active cost-aware-cut direction.
It is not a hardware timing result, an image-quality result, or a SIGGRAPH
contribution claim.

## Result

On the saved `pirate-g8` hierarchy, the recheck enumerated all **99** legal
single-parent threshold cuts. The stored 2,756-triangle cut has a projected
geometric error of **12.415384 px** and a bounding-sphere tile fan-out proxy
of **8,550** at an auto-framed 1920x1080 camera with 16-pixel tiles.

The proxy shows only a weak nearby cost trade: the next coarser legal cut saves
4 triangles and reduces the fan-out proxy to 8,460, but its projected error
jumps to **17.634098 px**. The next finer cut has 2,758 triangles and 8,550
fan-out. All 99 rows remain Pareto points because geometric error and the
coarse cost proxies trade monotonically; no threshold gives a clear win.

This closes the cheap “change only the threshold and use a screen-space
fan-out proxy” variant for this hierarchy. It does not close a controller that
measures rendered FLIP/silhouette/SSIM and complete hardware cost, which is
still the only remaining performance hypothesis.

## Limitations

- `tileFanout` is a projected bounding-sphere estimate, not a GPU counter.
- The error is stored accumulated geometric error, not rendered FLIP, SSIM, or
  silhouette error.
- One auto-framed camera is used; there is no culling, CPU selection, bytes, or
  complete frame-time measurement.
- The asset is a development control; no held-out or mobile conclusion follows.

## Reproduction

```powershell
python tools/mmgeo/analyze_tree_cost_frontier.py `
  out/target-budget-oracle-20261116/pirate-g8/lod_graph.json `
  --mesh out/codex-siggraph-homepage/third_party/meshoptimizer/demo/pirate.obj `
  --output out/target-budget-oracle-20261116/pirate-g8/tree_cost_frontier.json
```

| Artifact | SHA-256 |
|---|---|
| Analyzer | `f0d68c77b7f75b596fdc61c26b31c953dad33ec6bc1c50e516620057c02eb108` |
| Frontier JSON | `85e078993551a779488393ca4bfeb3d0b03ca76db79ca4fc0f7810c67f2d1baa` |

