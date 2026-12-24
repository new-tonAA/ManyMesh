# Candidate card: Normal-Cycle OT Placement (NCOTP), 2026-12-24

Status: **closed on the exposed torus development gate (2026-12-24).** See
[NORMAL_CYCLE_OT_PLACEMENT_RESULT_20261224.md](NORMAL_CYCLE_OT_PLACEMENT_RESULT_20261224.md).
The corrected Sinkhorn/centroid prototype folded 75 faces and lost 20.34 dB
PSNR versus QEM. Do not tune epsilon/regularization post hoc. This card
defines
a fixed-topology placement algorithm using optimal transport between
position-normal face measures. It is not a novelty claim or production
implementation.

## 1. State and representation

Represent an oriented triangle mesh by its face atoms

```text
mu_M = sum_f A_f delta_(c_f, n_f)
```

with face area `A_f`, centroid `c_f` and oriented unit
normal `n_f`. The source and current target meshes are linked by an
OT plan over source atoms `i` and target atoms `j` with
area-normalized marginals and dimensionless ground cost

```text
C_ij = ||c_i - c_j||^2 / D^2 + lambda (1 - n_i . n_j),
```

where `D` is the source bounding-box diagonal and
`lambda = 0.25`. The plan is solved with fixed entropic Sinkhorn
regularization `epsilon = 0.05` and 50 iterations.

## 2. Exact legal edit / solver operation

The edit changes only vertex positions of an existing valid triangle topology;
face count, connectivity, orientation, and boundary locks are unchanged. For
each outer iteration:

1. Build source/target face atoms from the current positions and solve the
   Sinkhorn plan `P` with area marginals.
2. For each target face `j`, form the transport barycenter
   `c_j* = sum_i P_ij c_i / sum_i P_ij`.
3. Solve the sparse quadratic placement problem

```text
min_x  sum_j m_j || (1/3) sum_{v in j} x_v - c_j* ||^2
       + beta sum_{edges (u,v)} || (x_u - x_v) - (x0_u - x0_v) ||^2
       + gamma sum_v ||x_v - x0_v||^2,
```

   where `m_j` is the normalized target area marginal,
   `beta = 0.05 * mean(m_j)` and `gamma = 1e-6 * mean(m_j)`.
4. Recompute target atoms and repeat for three outer iterations.

The sparse QP has three unknown coordinates per free target vertex; boundary
vertices, when present, are pinned. Output is a conventional mesh at the same
exact face count.

## 3. Claimed invariant or guarantee

- **Fixed topology and budget.** Vertex relocation cannot change the face
  count, face set, or oriented boundary. With locked boundary vertices, the
  boundary chain is preserved exactly.
- **Alternating surrogate decrease.** For a fixed plan, the quadratic
  placement step is solved globally over free positions. For fixed positions,
  the Sinkhorn step minimizes the entropic OT objective over plans. The
  alternating surrogate therefore decreases under the declared linearized
  placement energy and entropic OT objective, though the original nonlinear
  face-normal objective is not globally convex.
- **Rigid-motion covariance.** The ground cost uses relative positions and
  normals and is invariant to simultaneous rigid motions of both meshes.
- **Scope.** The guarantee is for the relaxed surrogate. It is not a
  full-source image bound, a guarantee against self-intersections, or a proof
  that the resulting face normals equal the transported normals.

## 4. Closest prior art and difference

- **CWF (2024)** optimizes movable surface sites with normal anisotropy and
  centroidal Voronoi energy, then dualizes a restricted Voronoi diagram.
  NCOTP keeps a supplied simplified topology fixed and uses a face-atom
  position-normal OT plan to move existing vertices.
- **Merigot, Meyron and Thibert (2017)** compute OT between a simplex soup and
  a point cloud for surface quantization/remeshing; **de Goes et al. (2011)**
  use OT for 2D shape simplification. NCOTP targets fixed-topology
  post-simplification placement with oriented face atoms and exact boundary
  locks.
- **Lindstrom-Turk (2000)** and appearance-driven simplification optimize
  vertex positions with rendered or geometric fitting. NCOTP instead uses a
  global transport plan between position-normal measures and a declared
  linearized centroid/edge surrogate.
- **VSIE exchange/local priority** uses view-sphere projected images; NCOTP
  uses an explicit source-to-target transport plan in geometric measure space
  and does not choose a topology or face budget.

The distinction is provisional and requires primary-source checking before
any novelty claim.

## 5. Strongest baselines and equal-resource comparison

- the repository's legal `ProgressiveQEM` output at the same exact face
  count (starting topology for the first placement test);
- meshoptimizer v1.3 at exact matched faces in the follow-up;
- source-reference 24-view flat-headlight PSNR/MSE, silhouette XOR,
  20,000-sample bidirectional surface distance and normal agreement,
  topology/boundary audit, and full NCOTP runtime.

## 6. Cheap falsification gate

On the exposed torus fixture:

1. Generate the legal QEM mesh at 768 faces from the 1,152-face source.
2. Run NCOTP (three outer iterations, fixed settings above) on that exact
   topology.
3. Render source, QEM, and NCOTP with 24 fixed non-scoring views at 32x32 and
   the same flat headlight shading; compute surface metrics and topology
   audit.
4. Reject NCOTP if it does not improve PSNR over QEM by at least 0.5 dB or
   reduce image MSE by at least 10%, if silhouette XOR, surface distance or
   normal agreement regresses, if any fold/topology failure appears, or if the
   prototype exceeds 120 seconds.

A pass opens a second-asset/meshopt control; no held-out or SIGGRAPH claim
follows from this gate.
