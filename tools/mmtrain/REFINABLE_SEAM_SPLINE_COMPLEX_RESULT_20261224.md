# Refinable Seam Spline Complex: algebraic seam-algebra result, 2026-12-24

**Decision.** The RSSC 1D seam algebra passes its pre-registered micro-gate on
a synthetic 3D seam chain. It remains a **provisional representation
direction**, not a cleared mesh method: no mesh, image, topology-of-assembled-cut,
HLOD-ASAP comparison, or cost result exists yet. The only next step justified by
this evidence is a two-patch mesh implementation and matched-face test.

## What was tested

The [candidate card](REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md)
represents an internal seam by a shared clamped cubic B-spline `C_S(t)` and
represents a node's seam detail by a nested knot level. The algebraic prototype
uses a synthetic 3D open seam chain with 12 control points and builds three
clamped cubic levels by Boehm/de Boor knot insertion.

The gate required:

1. knot-refined and base spline evaluations agree on random parameters within
   `1e-12`;
2. two independently refined levels agree at their common knot parameters
   within `1e-12`;
3. the chordal approximation error to a dense 2,048-sample reference curve
   decreases monotonically with knot level.

## Results

| Level | Control points | Unique knots / seam vertices | Seam edges | Max chordal approximation error |
|---:|---:|---:|---:|---:|
| 0 | 12 | 10 | 9 | 0.064814 |
| 1 | 21 | 19 | 18 | 0.025641 |
| 2 | 39 | 37 | 36 | 0.007026 |

Algebraic checks:

- maximum knot-refinement curve residual: `6.76e-16`;
- maximum independent-level confluence residual at common knots: `2.50e-16`;
- chordal approximation error decreased monotonically `0.064814 > 0.025641 >
  0.007026` as seam vertices increased `10 → 19 → 37`.

These checks verify the 1D seam-compatibility algebra only. They do not test
whether a triangle boundary strip can be reconstructed across different knot
levels, whether mixed cuts remain manifold/watertight at the assembled mesh
level, or whether the representation improves rendered quality or cost.

## Why this is a candidate

In the current locked-boundary hierarchy, internal seam vertices are source
vertices carried in every incident node; the seam-lock audit measured a
45.28% locked-vertex fraction on the frozen 79-node Monkey cut. RSSC replaces
the per-node locked seam state with a shared continuous seam curve plus a
discrete knot level. If a mesh-level boundary strip operator can realize the
common level, adjacent nodes need neither source-vertex locks nor per-neighbor
boundary meshes: both sides evaluate the same spline at common knots.

The closest prior work remains HLOD ASAP's neighbor-indexed progressive
boundary meshes, Quick-VDR dependencies, and classical hierarchical B-spline
refinement. This is a provisional distinction, not a novelty claim; full
primary-source review is still required.

## Limits and next decision

This result does **not** open a production implementation or a SIGGRAPH claim.
The next falsification step is a two-patch mesh with a shared spline seam:

1. reconstruct the boundary strip at two knot levels and verify exact
   assembled-cut seam continuity and manifold topology;
2. compare mixed-level spline seams with locked-border simplification and an
   HLOD-ASAP-style boundary control at equal realized faces;
3. reject if boundary-strip reconstruction cannot be made exact/cheap or if
   image/surface/cost metrics do not improve.

## Artifacts and reproduction

- Candidate card:
  [REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md](REFINABLE_SEAM_SPLINE_COMPLEX_CANDIDATE_CARD_20261224.md)
- Prototype:
  [probe_refinable_seam_spline_complex.py](probe_refinable_seam_spline_complex.py)
- Create-only receipt: `out/rssc-seam-spline-20261224.json`

Reproduce from the repository root:

```powershell
python -I tools/mmtrain/probe_refinable_seam_spline_complex.py `
  --output out/rssc-seam-spline-replay.json
```

No mesh-level, held-out, hardware, or SIGGRAPH result follows.

**Follow-up.** The [two-patch mesh result](REFINABLE_SEAM_SPLINE_COMPLEX_MESH_RESULT_20261224.md)
records the next minimal check: all nine mixed seam-level pairs assembled to
closed oriented fan meshes with Euler `2` and zero seam residual. It still
uses fan patches with no independent interior vertices and has no image or
cost result.
