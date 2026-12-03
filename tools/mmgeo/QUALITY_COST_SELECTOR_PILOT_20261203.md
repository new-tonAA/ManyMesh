# Quality-cost selector pilot

This is the first executable form of the single active performance hypothesis.
It is an offline selector only; it does not change the `.mmb` format, Filament
API, or production renderer.

## Method

For every legal node in the saved single-parent hierarchy, the selector takes
a quality-loss value and a cost value. For each possible quality ceiling it
recursively chooses either the node or all of its children, retaining the
cheaper legal option. The selected cut is the minimum-cost cut under that
ceiling. The cost table is deliberately injectable so a later receipt can use
complete GPU time, vertex work, tile/binning counters, or bytes rather than a
triangle proxy.

The current pilot derives quality from the graph's projected accumulated error
and cost from `node.tri`. Those are unit-test proxies, not evidence for a
performance claim.

## Pilot result

On the saved `pirate-g8` graph, 92 quality ceilings at or below the stored
selection's 12.415384-pixel error were evaluated. The selector chose the same
2,756-triangle, 44-node cut as the stored hierarchy (`matchesStoredSelection`
is `true`). This is expected for the triangle-cost proxy and does not show a
new method or an image-quality improvement.

The useful result is the executable contract: a measured per-node cost receipt
can now replace the proxy without changing the legal-cut solver. The next
experiment must populate that receipt from held-out rendered views and a real
hardware GPU, then compare against unmodified meshoptimizer v1.3.

A first software-only reference/candidate render is recorded in the [quality
preflight](QUALITY_PREFLIGHT_20261204.md); it supplies metric plumbing only,
not a performance or held-out claim.

## Reproduction

```powershell
python tools/mmgeo/select_quality_cost_cut.py `
  out/target-budget-oracle-20261116/pirate-g8/lod_graph.json `
  --mesh out/codex-siggraph-homepage/third_party/meshoptimizer/demo/pirate.obj `
  --output out/target-budget-oracle-20261116/pirate-g8/quality_cost_cut.json
```

| Artifact | SHA-256 |
|---|---|
| Selector | `ddefcf04597397623739447950de2845116c4082be670310e88abfe5fa019f67` |
| Pilot receipt | `afae46d0e23da7693cc922371b67c846d32036166a1f9a7f0a4b860b18e81b8b` |

