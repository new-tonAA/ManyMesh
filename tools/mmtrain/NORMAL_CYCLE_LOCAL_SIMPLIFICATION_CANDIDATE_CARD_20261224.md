# Candidate card: Normal-Cycle Local Simplification (NCLS), 2026-12-24

Status: **closed on the exposed torus gate (2026-12-24).** This card defined
a local edge-collapse energy and placement rule built from the full discrete
normal cycle of the affected star. It is not a novelty claim or production
implementation.

## 1. State and representation

Represent the affected neighborhood of an oriented triangle mesh by its
discrete normal-cycle atom measure in `R^3 x S^2`. Let `A_bar` be the mean
source face area and `L_bar` the median source edge length. The three atom
types are:

- **Face atom** for each affected face `f`:

```text
w_f = A_f / A_bar,   x_f = c_f,   n_f = oriented unit face normal.
```

- **Edge atom** for each edge `e` incident to an affected face with two
  incident faces `f, g` at dihedral angle `theta_e`:

```text
w_e = l_e theta_e / L_bar,   x_e = edge midpoint,
n_e = (n_f + n_g) / ||n_f + n_g||.
```

- **Vertex atom** for each vertex `v` of an affected face with angle defect
  `kappa_v = 2 pi - sum_incident angles`:

```text
w_v = kappa_v,   x_v = p_v,   n_v = angle-weighted unit vertex normal.
```

The atom direction enters the fixed characteristic kernel

```text
K((x,n),(y,m)) = exp(-||x-y||^2 / (2 L_bar^2))
                 * exp(-(1 - n.m) / 0.25).
```

For a local star `S`, concatenate its signed atoms and define the squared
normal-cycle discrepancy `E_NC = ||mu_old - mu_new||_K^2`.

## 2. Exact legal edit / solver operation

The legal edit is the existing orientation- and link-preserving edge collapse
`(u, v) -> u at x` from `ProgressiveQEM`, with locked boundaries unchanged.
For each active edge `(u, v)`:

1. Build the affected face set `inc[u] union inc[v]`, its vertex support, and
   the surrounding face support needed to evaluate every changed edge and
   vertex atom.
2. Evaluate `E_NC` at four locally defined placements: `p_u`, `p_v`, their
   midpoint, and the atom-mass barycenter of the old affected normal-cycle
   measure `sum |w_a| x_a / sum |w_a|`.
3. Keep only placements passing the existing collapse legality test. Place the
   collapse at the legal candidate minimizing `E_NC`; use that minimum as the
   edge-collapse queue cost.
4. Repeat until the target face count is reached.

The implementation reuses `ProgressiveQEM`'s link condition, duplicate-face
rejection, orientation cosine guard, and triangle-quality guard. It replaces
only the collapse cost and placement selection.

## 3. Claimed invariant or guarantee

- **True kernel discrepancy.** `E_NC` is the squared RKHS norm of the signed
  full normal-cycle atom difference. It is nonnegative, zero for identical
  atom measures, and invariant to rigid motions and vertex relabeling.
- **Curvature-aware state.** Face atoms encode area and orientation, edge
  atoms encode integrated mean-curvature direction, and vertex atoms encode
  integrated Gaussian curvature. The measure uses no scoring view and no
  finite direction samples.
- **Finite-candidate optimality.** For each edge, the chosen placement
  minimizes `E_NC` over the four declared candidate positions subject to the
  existing legal-mesh guards.
- **Topology invariance.** Face count, connectivity legality, boundary locks,
  and orientation guards are inherited from the legal edge-collapse kernel.
- **Scope.** This is a nondimensionalized atom surrogate for the full normal
  cycle, not an exact current-norm or occlusion bound. It does not guarantee
  global optimality, self-intersection freedom, or a rendered-image bound.

## 4. Closest prior art and difference

- **QEM / ProgressiveQEM / FA-QEM** accumulate plane, normal, area, or boundary
  quadrics per vertex. NCLS instead compares an oriented face-edge-vertex
  curvature measure with a characteristic kernel and makes no plane-quadric
  placement assumption.
- **NCVT (closed 2026-12-24)** used a face-only position-normal kernel as an
  exchange-group ranker on the Monkey trace; it omitted edge and vertex
  curvature atoms and did not perform legal local edge collapses. NCLS changes
  both the state (full normal cycle) and the edit mechanism (local collapse).
- **Varifold and normal-cycle shape analysis** establish the measure
  representation and kernel metrics; optimal-transport remeshing and CWF
  optimize free surface sites or restricted Voronoi diagrams. NCLS keeps the
  supplied topology and uses the normal-cycle discrepancy directly as a legal
  collapse energy and placement rule.
- **VSIE local and source-aware local prototypes (closed 2026-12-24)** used
  sampled view-sphere patch images or nearest source-face image patches. NCLS
  uses an analytic geometric-measure state with no view sphere or image grid.

The distinction is provisional and requires a full primary-source check
before any novelty claim.

## 5. Strongest baselines and equal-resource comparison

- the same unmodified `ProgressiveQEM` output at target 768 faces from the
  1,152-face exposed torus source;
- meshoptimizer v1.3 at exact matched faces in a follow-up only if this gate
  passes;
- 24 fixed non-scoring flat-headlight images at 32x32, silhouette XOR,
  20,000-sample bidirectional surface distance and normal agreement, topology
  audit, and full runtime.

## 6. Cheap falsification gate

On the exposed torus source (1,152 faces) and target 768 faces:

1. Run NCLS with the fixed kernel and atom settings above.
2. Reject if NCLS does not improve PSNR by at least 0.5 dB over QEM or reduce
   image MSE by at least 10%, if silhouette XOR, surface distance, or normal
   agreement regresses, if any fold, orientation inconsistency, or topology
   failure appears, if the exact target is missed, or if NCLS exceeds 120
   seconds.

Only a pass opens a second-asset/meshopt comparison. No held-out or SIGGRAPH
claim follows.
