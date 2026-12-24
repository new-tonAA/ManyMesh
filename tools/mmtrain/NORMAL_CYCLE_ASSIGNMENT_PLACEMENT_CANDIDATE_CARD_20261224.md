# Candidate card: Normal-Cycle Assignment Placement (NCAP), 2026-12-24

Status: **closed on the exposed torus gate (2026-12-24).** This card defined
a fixed-topology placement pass that assigns source face atoms to target face
atoms and solves a quadratic centroid/plane residual. It is not a novelty
claim or production implementation.

## 1. State and representation

Source and current target meshes are represented by face atoms

```text
(A_f, c_f, n_f)
```

with area, centroid, and oriented unit normal. The target topology and face
count are fixed (the initial target is a legal QEM output).

For each source face `i` and target face `j`, define the
dimensionless assignment cost

```text
C_ij = ||c_i - c_j||^2 / D^2 + 0.25 (1 - n_i . n_j),
```

where `D` is the source bounding-box diagonal. The target face gets
the area-weighted source centroid and normal of all source faces assigned to
it by a nearest-cost hard assignment.

## 2. Exact legal edit / solver operation

Only vertex positions of the fixed legal target topology change. For each
outer iteration:

1. Compute nearest-cost source-to-target face assignments.
2. For each target face `j` with assigned source area `m_j > 0`,
   form its source-area-weighted centroid `c_j*` and normalized
   source normal `n_j*`.
3. Solve the sparse quadratic

```text
min_x  sum_j m_j || (1/3) sum_{v in j} x_v - c_j* ||^2
       + alpha m_j sum_{v in j} (n_j* . (x_v - c_j*))^2
       + beta sum_edges || (x_u-x_v) - (x0_u-x0_v) ||^2
       + gamma sum_v ||x_v-x0_v||^2
```

   with `alpha = 0.25`, `beta = 0.05 * mean(m_j)`, and
   `gamma = 1e-6 * mean(m_j)`. Boundary vertices, when present, stay
   pinned.
4. Recompute target atoms and repeat for two outer iterations.

The target face count, connectivity, orientation, and oriented boundary are
unchanged by construction.

## 3. Claimed invariant or guarantee

- **Topology/budget invariance.** Vertex relocation changes no face, edge,
  boundary edge, or face count. Pinned boundary vertices remain exact.
- **Exact quadratic placement for a fixed assignment.** For fixed assignments
  and target normals, the quadratic is solved globally over free vertices.
- **Normal-cycle information is used.** Both position and orientation enter the
  source-target assignment and the placement residual; this is not solely
  geometric QEM or a scalar normal weight.
- **Scope.** Nearest-face assignment is not a globally optimal transport plan;
  the normal-plane term is a linearized placement regularizer, not an exact
  nonlinear image bound. No self-intersection or global renderer guarantee is
  claimed.

## 4. Closest prior art and difference

- **QEM and ProgressiveQEM** use accumulated plane quadrics and greedy
  collapse; NCAP starts from their legal topology and changes placement only.
- **Lindstrom-Turk and appearance-driven mesh optimization** optimize vertex
  positions with rendered or geometric fitting; NCAP uses source-to-target
  face-atom position-normal assignment and a fixed quadratic normal-plane
  residual.
- **CWF / OT remeshing** move free surface sites and dualize a restricted
  Voronoi diagram; NCAP keeps a supplied topology fixed and uses hard
  source-face assignment.
- **VSIE / normal-cycle OT prototypes** used view-sphere image or entropic
  transport; NCAP uses a local nearest assignment and a closed-form quadratic
  placement step.

The distinction is provisional and requires primary-source checking.

## 5. Strongest baselines and equal-resource comparison

- the same legal `ProgressiveQEM` output at target 768 faces;
- meshoptimizer v1.3 at exact matched faces in a follow-up;
- 24 fixed non-scoring flat-headlight images at 32x32, silhouette XOR,
  20,000-sample bidirectional surface distance/normal agreement, topology
  audit, and full runtime.

## 6. Cheap falsification gate

On the exposed torus source (1,152 faces) and QEM target topology (768 faces):

1. Run the two-iteration NCAP placement with the fixed settings above.
2. Reject if NCAP does not improve PSNR by at least 0.5 dB over QEM or reduce
   image MSE by at least 10%, if silhouette XOR, surface distance or normal
   agreement regresses, if any fold or topology failure appears, or if NCAP
   exceeds 120 seconds.

Only a pass opens a second-asset/meshopt comparison. No held-out or SIGGRAPH
claim follows.
