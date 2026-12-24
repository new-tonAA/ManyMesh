# Mechanism search delta after the 2026-12-24 closures

Date: 2026-12-24. This is a bounded 2026 literature scan and a mechanism-level
duplicate preflight, not a candidate or a measurement. No implementation,
rendering run, commit, or push was part of this pass. The active objective
remains a new simplification/LOD mechanism that beats QEM and meshoptimizer on
rendered quality and complete cost under the repository's topology and cut
contracts.

## New primary-source hits (2026)

| Work | What the checked source establishes | Consequence for ManyMesh |
|---|---|---|
| VoroDuce, arXiv 2026-10-15, *Massively Parallel 3D Voronoi Simplification with Volume-Aware Edge Collapse* | Formalizes Voronoi reduction as greedy edge collapse on the dual Delaunay tetrahedralization; models convex cell intersections as truncated prismatoids for a volume-aware error and GPU parallelism; evaluates up to one million volumetric primitives. | This is volumetric-cell/function simplification, not authored surface raster LOD. Volume-aware collapse and truncated-prismatoid error do not supply a new rendered-quality mechanism for triangle meshes. A surface adaptation would still need an operation or guarantee beyond QEM and the closed VPQS/APQS local volume/area constraints. |
| DJM, SIGGRAPH 2026 (already screened in full text in `differentiable-mesh-prior-art-recheck-20261214.md`) | Couples QEM to a tracked bijective input-to-base mapping, displacement-Jacobian distortion guards, progressive constraint relaxation, and a base-mesh-plus-displacement representation. | Closes Jacobian/low-distortion patch fitting or displacement-base construction as a standalone new mechanism. A ManyMesh delta must go beyond a Jacobian guard or fixed-topology image fitting (Hasselgren, DiffSimp, and closed CF-QL). |
| *Intrinsic Meshing of Closed Surfaces Using Geodesic Distances*, arXiv 2026-07-06 | Builds intrinsic triangulations by local swaps, splits, collapses, and triangle splits directly on the surface, with intrinsic distances, a characteristic length field, and angle criteria; validates on Thingi10K. | Closes generic intrinsic/geodesic remeshing as a new mechanism. CWF is already the strong remeshing baseline. The source reports no rendered-image or render-cost result. |
| *Structural MAT: Clean and Scalable Medial Axis Simplification via Explicit Surface Correspondence*, arXiv 2026-05-04 | Simplifies medial axis transforms while maintaining explicit surface correspondence and structural alignment. | Medial-axis simplification is active prior art; the repository's medial-axis image-loss screen already closed that route for ManyMesh's rendered objective. |
| *Fast Voxelization and Level of Detail for Microgeometry Rendering*, arXiv 2026-04-14 | Parallel voxelization plus hierarchical SGGX clustering for distance-dependent microgeometry LoD in path tracing. | Different representation (voxel/microgeometry scattering) and renderer; it does not open a triangle-mesh cluster-cut mechanism. |
| *Love Handles: Decimation for Deformation Handles with Compact Support and Low Memory Footprints*, arXiv 2026-08-18 | Decimates deformation-handle sets for reduced-order elastodynamics without altering input geometry. | Different task (simulation ROM); no raster image, geometry-simplification, or cost claim applies. |
| FEM/spline coarsening hits: *Analysis-aware interface coarsening ... equilibrated flux estimator* (2026-07-13) and *Algebraic coarsening of hierarchical splines with guaranteed error control* (2026-11-11) | A posteriori error estimates and guaranteed-error coarsening in numerical discretizations. | Adjacent guaranteed-error coarsening; neither targets rendered images or legal triangle cluster-DAG cuts. Generic certified coarsening is established, and 2026 Hausdorff-bounded QEM (PQ-Free HD) already occupies the geometric-bound space. |

## Bounded external-index scan (2026-12-24)

DBLP's public API returned a bot-check page instead of JSON, so it was not
usable in this pass. OpenAlex 2025-2026 queries for `mesh simplification`,
`level of detail mesh rendering`, and `meshlet` returned mainly QEM variants,
application-domain simplifiers, and learning-based surveys. The relevant
graphics hits already in the repository screens are Appearance-Preserving Scene
Aggregation (TOG 2025), VertexRegen (ICCV 2025), UltraMeshRenderer (TOG 2025),
ReSTIR LOD (SIGGRAPH 2026), Fast Voxelization/LoD for microgeometry, and
Alfrink/Rossmann clustered simplification; the remaining hits were QEM
applications, building/terrain/hex meshes, or adjacent representations. No new
admissible mechanism was identified; this is a bounded index check, not a
systematic review.

## Duplicate preflight of considered directions

### 1. Locked-fraction-minimizing hierarchy construction

State/operation considered: build the cluster hierarchy by balanced min-cut or
seam-amortized partitioning so that a fixed-face mixed cut locks fewer vertices
to source positions; use the exact Euler identity `F = 2I + 2V_b - B - 2 chi`
and the isoperimetric scale model `L ~ c sqrt(k/F)` from the 12-27 audit.

Closure and prior-art check: the exact-new-lock objective is already closed on
both position counts and raw IDs (`PARTITION_LOCK_CUT_RESULT_20261220.md`,
`PARTITION_RAW_LOCK_CUT_RESULT_20261221.md`), boundary-length grouping is closed
(`BOUNDARY_LENGTH_GROUPING_SCREEN_20261205.md`), and boundary unlock/dilation
variants are closed. The prior-art review already records progressive boundary
propagation (Quick-VDR; Du and Chiang), HLOD-ASAP's progressive boundary
portions in bijection with neighbors (Ladeuil et al. 2026), Alfrink and
Rossmann's clustered simplification, and Nanite's cluster grouping. Decision:
the count/length constructions have no new operation or guarantee here; do not
reopen without a materially new boundary-state representation.

### 2. Surface-projected or Jacobian patch re-placement on the exchange lattice

State/operation considered: keep the commuting-exchange decomposition, but
re-place each added patch's interior vertices by a continuous-surface fit
(distance plus normal) with the rim fixed, then run exact-savings selection.

Closure and prior-art check: this is a fixed-topology local surface fit. DJM
already couples QEM to tracked bijective maps and Jacobian distortion guards;
Hasselgren et al., DiffSimp, and the closed CF-QL/fixed-topology fitting lines
cover the image-fitted and regularized variants. The 12-31 relative-cap result
shows the stock-derived exchange lattice lacks jointly feasible subsets even
for geometry-only arms on the small assets. Decision: a selector change or
ordinary patch refit is not a new mechanism. A successor would need a
patch-generation operation with a proved non-inferior surface guarantee at each
exact target, beyond DJM and progressive boundary propagation.

### 3. Certified Hausdorff or bounded-error simplification

Closure and prior-art check: PQ-Free HD (Hu and Chen, TOG 45(4), 2026),
certified GPU Hausdorff distance (Fan et al., same issue), and Alfrink and
Rossmann's quantifiable clustered error already occupy the geometric-bound and
Hausdorff-bounded QEM space, as recorded in
`CERTIFIED_HAUSDORFF_SIMPLIFICATION_PRIOR_ART_DELTA_20261227.md`. Decision: no
standalone error-bound claim is available; any per-cut guarantee must name a
new operation or contract beyond these baselines.

### 4. Intrinsic, CVT, or anisotropic remeshing

Closure and prior-art check: CWF is already the strong CVT/normal-anisotropy
baseline; Intrinsic Meshing (2026), texture-aware remeshing (Knodt and Baek,
SIGGRAPH 2026), and texture-aware simplification (Liu, Zhang, and Yuksel, TOG
2025) cover the remeshing and texture-signal space. Decision: established
control space, not a new mechanism.

## Remaining admissible targets

Two precise open problems survive this screen; neither has a candidate today.

1. **Geometry-feasible exchange construction.** Generate a family of
   independent patch exchanges whose exact-savings subsets contain a
   continuous-surface non-inferior subset at every exact target face count,
   while preserving the view-dependent rendered-SSE gains. The operation must
   be a new patch-generation mechanism with a non-inferiority contract, not a
   selector or an ordinary fixed-topology fit.
2. **Crack-free cuts without source-position locking.** Represent mixed cuts so
   that independently simplified boundaries remain watertight without locking
   boundary vertices to source positions, with a per-cut error guarantee.
   The mechanism must clear Quick-VDR/Du-Chiang/HLOD-ASAP progressive boundary
   propagation and 2026 certified-Hausdorff QEM.

## Decision

No candidate is opened or cleared. No prototype was run because no direction
survived the duplicate and prior-art screen. Continue source-led mechanism
search; reopen only on a new state representation, solver operation, or
mesh-specific guarantee, then freeze a cheap falsification gate before any
evaluation.

Subsequent follow-up (same date): the equal-budget zero-sum cycle exchange
(EBCE) direction was written as a candidate card and failed its structural
preflight on the exposed torus (only 2/12 pair decompositions valid, per-view
oracle `-0.23%` pooled SSE). See
[EBCE result](../../tools/mmtrain/EQUAL_BUDGET_CYCLE_EXCHANGE_RESULT_20261224.md).
