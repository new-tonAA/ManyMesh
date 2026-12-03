# Triangle/vertex work frontier screen

This is a geometry-only preflight for the active performance direction.  It
asks whether the stored cut in an existing ManyMesh hierarchy is strictly
dominated by another legal accumulated-error cut when both triangle work
(proxy for tile binning) and unique canonical positions (proxy for vertex
shader work) are counted separately.

The strongest comparator is the stored cut in the same hierarchy.  A candidate
would advance only if a legal cut had no larger serialized error, no more
triangles, and no more unique positions, with at least one strict reduction.
That result would then require rendered FLIP/silhouette/SSIM and real GPU
timing before making a performance claim.

## Result

No stored cut was strictly dominated.  In each tested graph every one of the
legal accumulated-error thresholds remained on the three-dimensional proxy
frontier:

| Development graph | Legal thresholds | Frontier rows | Stored triangles | Stored unique positions | Stored error |
|---|---:|---:|---:|---:|---:|
| `current-monkey30` | 241 | 241 | 7,456 | 3,814 | 0.0363664 |
| `targetbudget-repeat/rep-01/pirate-g8` | 97 | 97 | 2,756 | 1,533 | 0.0239683 |
| `torus-final` | 21 | 21 | 382 | 191 | 0.0607790 |

This closes the cheap **same-tree threshold plus exact unique-vertex proxy**
variant.  It does not show that the hierarchy is cost-optimal on hardware: the
frontier is monotone, and no candidate has yet been rendered or timed.

## Protocol and limits

- MMB v4-v7 node indices are mapped through the canonical-position table;
  duplicate references are counted once per cut.
- Legal cuts are the single-parent accumulated-error threshold cuts, so parent
  and child legality is preserved.
- Triangle count is only a binning-work proxy; unique positions are not a
  post-transform cache-miss count.
- Error is serialized geometric error, not held-out LDR-FLIP, SSIM, PSNR, or
  silhouette error.
- These are reused development graphs.  There is no phone, complete-frame,
  power, or held-out generalization result.

## Reproduction

```powershell
python tools/mmgeo/analyze_cut_vertex_bin_frontier.py `
  out/targetbudget-repeat-control-20261116/rep-01/pirate-g8/lod_graph.mmb `
  --output out/targetbudget-repeat-control-20261116/rep-01/pirate-g8/cut_vertex_bin_frontier.json
```

| Artifact | SHA-256 |
|---|---|
| Analyzer | `f102a189e2e3a19ecb49af575a47453461d0ffaa1872586cbc4a1a46da3637ad` |
| `current-monkey30` receipt | `dc970ea42f97363648a1184668be4b517c4a952cf2ef7e32124feb846ff57a4f` |
| `pirate-g8` receipt | `098caa262f39ec3e3f31b86cdf6d1cbd6800324d45fe4420308a7210cc23dfaa` |
| `torus-final` receipt | `f0b86851fa3aad900d2c0f96ceaac0f16d828dc717aef18e15c1960244532ca2` |

The last hash is shown with the repository's generated-receipt path and is
kept only as an audit pointer; the tracked analyzer is the reproducible
artifact.
