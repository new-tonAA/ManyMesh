# Refinable Seam Spline Complex: two-patch mesh result, 2026-12-24

**Decision.** The RSSC seam-level reconstruction passes its minimal two-patch
mesh gate: all nine pairs of node seam levels assemble to a closed, oriented
manifold fan mesh with zero seam-position residual. This remains a
**provisional representation direction**, not a cleared method: the prototype
uses fan patches with no independent interior vertices and has no rendered
image, complete boundary-strip, hierarchy, or cost result yet.

## What was tested

The [candidate card](REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md)
defines a shared refinable cubic B-spline for each internal seam. The mesh
prototype builds a synthetic closed seam loop from a periodic cubic B-spline
and two fan patches with centers at `(0,0,±1.2)`. Seam levels use `12`, `24`,
and `48` periodic samples; for a pair `(levelA, levelB)`, the common seam level
is `max(levelA, levelB)`. Each patch's fan boundary strip is reconstructed at
the common level from the same shared spline, with opposite seam orientation
so the assembled surface is consistently oriented.

The gate required all nine level pairs to produce:

- exact seam-position equality between the two independently evaluated patch
  boundaries (`<= 1e-12`);
- every assembled edge incident to exactly two faces, zero boundary and
  non-manifold edges, zero degenerate/duplicate faces, consistent orientation;
- chordal seam approximation error decreasing monotonically as the knot level
  increases.

## Results

Curve closure residual at `t=0` versus `t=1`: `1.28e-16`.

| Seam level | Seam vertices / edges | Max chordal approximation error |
|---:|---:|---:|
| 0 | 12 | 0.038525 |
| 1 | 24 | 0.009697 |
| 2 | 48 | 0.002436 |

All nine pairs `(levelA, levelB) in {0,1,2}^2` passed the mesh audit. For
example:

| Pair | Common level | Seam vertices | Total fan faces | Vertices / edges | Euler characteristic | Seam residual |
|---|---:|---:|---:|---:|---:|---:|
| (0, 0) | 0 | 12 | 24 | 14 / 36 | 2 | 0.0 |
| (0, 1) | 1 | 24 | 48 | 26 / 72 | 2 | 0.0 |
| (0, 2) | 2 | 48 | 96 | 50 / 144 | 2 | 0.0 |
| (1, 2) | 2 | 48 | 96 | 50 / 144 | 2 | 0.0 |
| (2, 2) | 2 | 48 | 96 | 50 / 144 | 2 | 0.0 |

The `(0,0)` cut uses 12 seam vertices and 24 total fan faces, versus 48 seam
vertices and 96 faces at the finest source level; the corresponding seam
approximation error is `0.038525`. This is a structural seam-cost/accuracy
tradeoff only, not a rendered-quality measurement.

## Scope and limits

- The boundary strip is a fan from one center in each patch; no independent
  interior ring or arbitrary interior simplification is preserved yet.
- The prototype is a synthetic closed double-cone-like fan surface, not the
  exposed torus, Monkey, or a real ManyMesh hierarchy.
- No image metrics, hardware cost, HLOD-ASAP baseline, or external-boundary
  contract were measured.
- The next gate is a two-patch mesh with independent interior vertices and a
  real partial boundary strip, followed by exact-face image/surface/cost
  comparison against locked-border and HLOD-ASAP-style controls.

## Artifacts and reproduction

- Candidate card:
  [REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md](REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_rssc_two_patch_mesh.py](probe_rssc_two_patch_mesh.py)
- Create-only receipt: `out/rssc-two-patch-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_rssc_two_patch_mesh.py `
  --output out/rssc-two-patch-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

**Follow-up.** The [fixed-interior two-patch result](REFINABLE_SEAM_SPLINE_COMPLEX_INTERIOR_MESH_RESULT_20261224.md)
adds fixed six-vertex inner rings and separate cap faces; all nine mixed
level pairs remain closed oriented manifolds with zero seam residual while the
cap/interior faces stay fixed and only the boundary strip changes.
