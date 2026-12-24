# Candidate card: Normal-Cycle Varifold Transport (NCVT), 2026-12-24

Status: **closed on the exposed Monkey face-atom rank gate (2026-12-24).**
See
[NORMAL_CYCLE_VARIFOLD_TRANSPORT_RESULT_20261224.md](NORMAL_CYCLE_VARIFOLD_TRANSPORT_RESULT_20261224.md).
Mean Spearman was 0.3421 (gate >0.35) and it beat D on 3/5 budgets (gate
>=4/5). This card is retained as the pre-registered proposal; it is not a
novelty claim or authorization to change production code.

## 1. State and representation

Represent an oriented triangle mesh as a **discrete normal-cycle measure** in
`R^3 x S^2`. The basic face part is

```text
mu_M = sum_f A_f delta_(c_f, n_f),
```

where `A_f`, `c_f`, and `n_f` are face area, centroid, and oriented unit
normal. The full normal cycle additionally contains edge and vertex curvature
atoms (edge length times dihedral angle on the sphere arc; vertex angle defect
on its normal cone); those atoms can be added without changing the transport
formulation.

For a local patch or an exchange pair `(a, b)`, the state is the signed
measure difference `mu_a - mu_b`. Its mass is not normalized: area production
and removal are part of the cost.

## 2. Exact legal edit / solver operation

The primary edit is a **boundary-preserving local disk replacement** (an edge
collapse or a legal exchange group) `a -> b`. The cost of the edit is a
position-normal transport discrepancy `D_NC(a, b)` between `mu_a` and
`mu_b`:

- the exact form is an unbalanced `W_1` (or `W_2`) distance under
  `d((x,n),(y,m))^2 = ||x-y||^2 + lambda d_(S^2)(n,m)^2`;
- the cheap kernel form is the area-weighted varifold RKHS norm

```text
K((x,n),(y,m)) = exp(-||x-y||^2 / (2 sigma_x^2))
                 * exp(-(1 - n.m) / sigma_n^2),
D_K(a,b)^2 = <mu_a - mu_b, K (mu_a - mu_b)>.
```

A greedy or local-search simplifier uses `D_NC(a,b)` as the priority or
acceptance cost while preserving the exact oriented boundary. An exact-budget
commuting-exchange subset uses the same additive group costs in a 0-1
knapsack; that trace is a controlled diagnostic, not the only intended solver.
If a transport plan is available, its barycentric target can also update vertex
placement for a fixed target topology.

## 3. Claimed invariant or guarantee

- **Measure metric.** For a characteristic kernel, `D_K` is a true RKHS norm
  distance on the finite area-normal measure; it is zero for identical measures
  and is invariant to rigid motions and vertex relabeling.
- **All-view projected-area control.** Let `nu_M = sum_f A_f delta_(n_f)` be
  the unoriented face-normal marginal. For every orthographic direction `v`,
  the multiplicity-weighted projected area is
  `P_M(v) = integral |n.v| d nu_M(n)`. Since `n -> |n.v|` is 1-Lipschitz on
  `S^2`, Kantorovich-Rubinstein gives

```text
sup_v |P_M(v) - P_N(v)| <= W_1(nu_M, nu_N).
```

  Thus an exact `W_1` normal-marginal cost gives an all-view, sample-free
  projected-area certificate. With fixed flat lighting
  `I(v)=c0+c1|n.v|`, the unoccluded global radiance sum obeys the same bound
  with factor `c1`. The full position-normal measure extends this to any
  spatially weighted Lipschitz functional on `R^3 x S^2`.
- **Certificate scope.** The bound is on multiplicity-weighted projected area
  or unoccluded integrated radiance. It does not bound z-buffer occlusion,
  per-pixel appearance, Hausdorff distance, or self-intersections; those remain
  empirical gates. The kernel surrogate is a fast proxy; the exact `W_1`
  certificate is evaluated separately when a candidate mesh is scored.

## 4. Closest prior art and source-checked difference

- **Normal cycle and varifold shape analysis.** Cohen-Steiner and Morvan
  define the normal cycle of polyhedra; Charon and Trouve use varifold
  representations and kernel metrics for shape registration. These establish
  the measure representation and metric ingredients, not an LOD simplification
  solver.
- **Optimal transport for surface quantization/remeshing.** Merigot, Meyron,
  and Thibert (2017) compute optimal transport between a simplex soup and a
  point cloud for surface quantization/remeshing; de Goes et al. (2011) use OT
  for 2D shape reconstruction/simplification; CWF (2024) combines normal
  anisotropy and a restricted Voronoi/CVT energy. They do not use a
  position-normal normal-cycle measure as a boundary-preserving LOD edit or
  exact-budget exchange cost.
- **QEM and normal memory.** Garland-Heckbert plane quadrics, FA-QEM, and the
  2026 IMC additive normal-memory artifact use local geometric/normal
  statistics; the additive second normal tensor is already a QEM block. NCVT
  is a measure over position and normal, not a per-vertex covariance or a
  first-order QEM reweighting.
- **Earlier ManyMesh view-sphere kernel (closed 2026-12-23).** That kernel used
  only the absolute normal dot product, nearest-centroid face matching, and
  area normalization; it correlated poorly with rendered change. NCVT adds
  spatial position, unnormalized area mass, signed orientation, and a
  transport/metric formulation. This is the specific distinction to test, not
  an assumption of novelty.

A bounded arXiv/Crossref check found no direct primary source for
normal-cycle/varifold transport mesh simplification. This is a search gap, not
proof of priority; full-text comparison with the OT-remeshing and varifold
literature remains required before a novelty claim.

## 5. Strongest baselines and equal-resource comparison

- archived view-independent geometry selectors `D`, `N`, `A`, `C`, and
  the archived three-axis fitted `XYZ` selector on the frozen Monkey exchange
  trace;
- the frozen static `ico12 + 0.01 N` selector and same-face meshoptimizer
  v1.3 snapshots;
- QEM/CornerSimplifier and CWF where a geometry-only comparison is used;
- exact same group face sets, face savings, target budgets, eight oblique
  scoring views, 48x48 four-sample CPU rasterizer, and archived raw SSE terms.

The new cost must pay its own transport/kernel computation time and must not
use scoring-view information during selection.

## 6. Cheap falsification gate

On the frozen exposed Monkey endpoint trace (five budgets, 1,709 exchange
groups, 274/286/391/372/386 groups):

1. Compute `D_K` for every exchange group from the source positions and the
   two archived face sets. Use fixed `sigma_x = median source edge length` and
   `sigma_n = 0.5`, with unnormalized area mass and signed normal dot product.
2. Compare each budget's per-group `D_K` ranking with the archived linear
   eight-oblique-view diagonal SSE coefficients in
   `out/endpoint-bucket-20261221.json` using Spearman correlation.
3. Reject NCVT as a metric candidate if its five-budget mean Spearman is at
   most `0.35`, if it fails to beat `D` on at least `4/5` budgets, or if it
   fails to beat archived `XYZ` on at least `3/5` budgets.
4. Also reject if the kernel is not nonnegative/consistent on the exchange
   pairs, if any group is skipped, or if cost construction plus scoring
   preparation exceeds the archived geometry-selector budget by more than
   `5x`.

Only a pass opens a development prototype for a normal-cycle-guided local
simplifier and matched-face/rendered comparison. No held-out cohort, complete
cost, or SIGGRAPH claim is implied by this gate.

