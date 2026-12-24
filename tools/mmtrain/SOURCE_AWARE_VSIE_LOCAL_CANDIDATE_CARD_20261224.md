# Candidate card: Source-Aware VSIE Local Simplification, 2026-12-24

Status: **closed on the exposed torus development gate (2026-12-24).** See
[SOURCE_AWARE_VSIE_LOCAL_RESULT_20261224.md](SOURCE_AWARE_VSIE_LOCAL_RESULT_20261224.md).
The source-referenced local priority lost 19.53 dB PSNR versus QEM and
regressed image/silhouette/surface metrics. Do not tune this configuration.
This card tested a
source-referenced version of the view-sphere image energy as a local collapse
priority. It is not a novelty claim or production implementation.

## 1. State and representation

The source mesh is fixed with vertex positions `p_s` and faces
`F_s`. A current legal mesh has positions `p` and faces
`F`. For a candidate edge collapse, the affected current faces
`P_old` are mapped to a local source patch `P_src` by taking,
for each affected face centroid, the nearest source face centroid (fixed
KD-tree). The remapped nondegenerate faces form `P_new`.

Each patch is represented by its orthographic flat-headlight image over the
view sphere:

```text
I_P(v,u) = sum_{f in P} (c0 + c1 |n_f . v|) 1[P_v f contains u],
```

with local z-buffering.

## 2. Exact legal edit / solver operation

The legal edit is an ordinary closed-mesh edge collapse satisfying the
existing link, orientation and triangle-quality guards. Its priority is the
change in source-referenced view-sphere image error:

```text
Delta_VSIE(u,v;x*) = E_VSIE(P_src, P_new(x*)) - E_VSIE(P_src, P_old),
```

where `E_VSIE(A,B)` is the view-sphere integrated L2 image
difference of A and B over the common projected bounds. The prototype uses
12 fixed Fibonacci directions and 8x8 local patch rasters, pushes one
QEM-optimal placement per legal edge (midpoint fallback), and pops the
minimum until the exact target face count is reached. It regenerates affected
edge candidates after every collapse.

## 3. Claimed invariant or guarantee

- **Topology and budget.** All legality and exact-face-count properties come
  from the inherited guard set; closed-mesh collapses remove two faces each,
  so a parity-matching target is hit exactly.
- **Source-referenced local image cost.** The continuous objective is the
  change in full-view-sphere image L2 error of the local patch against its
  source patch, rather than similarity to the previous simplified patch.
- **Rigid-motion covariance and all-view integration.** The continuous
  objective uses relative geometry and integrates over the view sphere; the
  prototype uses a declared finite quadrature.
- **Scope.** The source patch mapping is approximate (nearest source face per
  affected face), occlusion outside the patch is ignored, and no global
  surface or renderer bound is claimed. The global quality gate is empirical.

## 4. Closest prior art and difference

- **Lindstrom-Turk image-driven simplification (2000)** scores collapses with
  rendered source-image differences over fixed views. Source-Aware VSIE uses
  a view-sphere integrated projected image energy and a locally matched source
  patch.
- **The closed VSIE exchange/local tests** either compared patch a to patch b
  or selected exchange groups; this candidate compares each new patch directly
  to its source patch.
- **Normal-cycle OT/varifold and CWF** use surface/normal measures or CVT
  remeshing; this candidate keeps a standard legality-preserving collapse
  solver and changes only the source-referenced image-space priority.

The distinction is provisional and a full source/citation review is required
before any novelty claim.

## 5. Strongest baselines and equal-resource comparison

- the repository's legal `ProgressiveQEM` on the same source and exact
  target face count;
- meshoptimizer v1.3 at exact matched faces in a follow-up;
- 24 fixed non-scoring views at 32x32 for final flat-headlight PSNR/MSE and
  silhouette XOR, plus 20,000-sample bidirectional surface distance and
  normal agreement, topology audit, and full prototype runtime.

## 6. Cheap falsification gate

On the exposed torus fixture:

1. Run QEM and Source-Aware VSIE on the same legal 1,152-face source to exact
   target 768 faces; use one QEM placement per edge for both arms and the
   fixed 12-direction/8x8 local quadrature for the candidate.
2. Reject if Source-Aware VSIE does not improve PSNR over QEM by at least
   0.5 dB or reduce image MSE by at least 10%, if silhouette XOR, surface
   distance or normal agreement regresses, if any folded/degenerate or
   topology failure appears, or if the prototype exceeds 300 seconds.

A pass opens a second-asset and meshopt comparison; no held-out or SIGGRAPH
claim follows from this gate.
