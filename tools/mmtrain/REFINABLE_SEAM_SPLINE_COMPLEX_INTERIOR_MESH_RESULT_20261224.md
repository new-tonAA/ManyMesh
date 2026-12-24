# Refinable Seam Spline Complex: fixed-interior two-patch mesh result, 2026-12-24

**Decision.** The RSSC fixed-interior two-patch prototype passes its
seam-level boundary-strip gate: all nine mixed node-level pairs assemble to a
closed, oriented manifold with Euler characteristic `2`, zero seam-position
residual, and fixed interior vertices/cap faces in every pair. This is still a
**provisional representation direction**, not a cleared method: the interior
is a fixed fan cap plus one fixed inner ring, and no rendered image, complete
arbitrary-interior simplification, real hierarchy, or cost result exists yet.

## What was tested

The [candidate card](REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md)
shares one periodic cubic B-spline seam loop between two patches. Each patch
has `7` fixed interior vertices (`1` center + `6` inner-ring vertices) and `6`
fixed cap triangles. Its boundary strip connects the fixed inner ring to the
seam at levels `12`, `24`, or `48` seam vertices; the strip has `6 + n`
triangles at seam vertex count `n`. For a mixed cut, both strips are
reconstructed at the common level `max(levelTop, levelBottom)` using the same
shared spline and opposite seam orientation.

The gate required all nine mixed pairs to produce:

- fixed interior vertices and cap faces unchanged across seam levels;
- exact seam-position agreement between independently evaluated patch
  boundaries (`<= 1e-12`);
- closed, oriented manifold topology: zero boundary/non-manifold/degenerate/
  duplicate faces and Euler characteristic `2`;
- monotone reduction of chordal seam approximation error as the seam level
  increases.

## Results

Curve closure residual: `1.28e-16`.

| Seam level | Seam vertices | Strip faces per patch | Cap faces per patch | Fixed interior vertices per patch | Max chordal error |
|---:|---:|---:|---:|---:|---:|
| 0 | 12 | 18 | 6 | 7 | 0.038525 |
| 1 | 24 | 30 | 6 | 7 | 0.009697 |
| 2 | 48 | 54 | 6 | 7 | 0.002436 |

All nine pairs passed. Representative assembled cuts:

| Pair | Common level | Seam vertices | Total faces | Vertices / edges | Euler | Seam residual | Signed volume |
|---|---:|---:|---:|---:|---:|---:|---:|
| (0, 0) | 0 | 12 | 48 | 26 / 72 | 2 | 0.0 | 1.852926 |
| (0, 1) | 1 | 24 | 72 | 38 / 108 | 2 | 0.0 | 1.884609 |
| (0, 2) | 2 | 48 | 120 | 62 / 180 | 2 | 0.0 | 1.892631 |
| (2, 2) | 2 | 48 | 120 | 62 / 180 | 2 | 0.0 | 1.892631 |

Every assembled cut had zero boundary/non-manifold/degenerate faces,
consistent orientation, and Euler characteristic `2`. The fixed-interior check
held for all pairs: `7` interior vertices and `6` cap faces per patch were
independent of the seam level, while only the boundary strip changed from
`18 → 30 → 54` faces per patch for `12 → 24 → 48` seam vertices.

## Scope and limits

- The interior is a fixed fan cap plus a fixed six-vertex ring, not an
  arbitrary simplified interior mesh; arbitrary interior triangulations still
  need to be tested.
- The prototype is a synthetic double-dome-like surface, not the exposed
  torus, Monkey, or a real ManyMesh hierarchy.
- No rendered images, source external-boundary contract, HLOD-ASAP-style
  control, hardware timing, or complete cost was measured.
- The next gate is a real two-patch mesh with independent interior
  simplification and exact-face image/surface/cost comparison against
  locked-border, HLOD-ASAP-style, and QEM/meshopt controls.

## Artifacts and reproduction

- Candidate card:
  [REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md](REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_rssc_two_patch_interior_mesh.py](probe_rssc_two_patch_interior_mesh.py)
- Create-only receipt: `out/rssc-two-patch-interior-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_rssc_two_patch_interior_mesh.py `
  --output out/rssc-two-patch-interior-replay.json
```

No production C++, held-out asset, hardware timing, or SIGGRAPH claim follows.

**Follow-up.** The [real-torus quality result](REFINABLE_SEAM_SPLINE_COMPLEX_REAL_TORUS_RESULT_20261224.md)
tested exact 768-face two-patch cuts and closed this quality direction: seam
refinement from level 12 to 24/48 reduced PSNR from 30.87 to 29.58/27.90 dB
while all topology and exact-budget checks passed.
