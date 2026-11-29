# Filament FSR1 shared-DAG secant optimizer, one-step development gate

Status: **geometry-only preflight passed; image phase not yet run.** This is a
single-asset development experiment. It tests whether the validated midpoint
adjoint can drive one legal shared-position update that improves held-out
images under Filament's final half-resolution MSAA plus FSR1 path. It is not a
novelty claim. No candidate images or image-quality scores have been inspected.

### Geometry-only preflight amendment

The first corrected unsmoothed-direction preflight found 0/32 eligible fields
for the 5,290-face exact-face control (seed `20261205`), because dense
high-frequency perturbations violated the symmetric face-normal floor before
reaching the minimum epsilon. An earlier attempt was invalidated by a vertex-map
indexing bug and produced no images. This amendment was made before any
candidate rendering or quality inspection: retain all seeds, pool size,
selection order, epsilon bounds, and geometry gates, but graph-smooth each raw
Rademacher field with the fixed operator below. If any entity still has fewer
than 32 eligible fields, the experiment stops before rendering. Do not tune the
filter in response to image scores.


## Decision question

Can one Rademacher/secant-gradient update of the shared MMLG position field
across three legal cuts reduce held-out source-relative error after Filament
FSR1, compared with separately updated exact-face meshoptimizer/QEM cuts under
the same directional-probe budget, without violating shared-position,
boundary, face-count, or topology constraints?

SPSA and image-driven mesh fitting are established methods. This gate tests the
specific shared MMLG DAG plus Filament FSR1 setting and may reject it; it cannot
establish SIGGRAPH novelty.

## Frozen assets, hierarchy, and rendering

- Asset: Thingi10K train item 84736, the 10,580-face OBJ used by the existing
  multi-cut study. Use its pinned source hash and CC-BY attribution recorded in
  `CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.md`.
- Reuse the byte-identical MMLG v7 hierarchy and cuts at 2,286, 5,290, and
  7,934 faces, with 1, 29, and 83 selected nodes. All three cuts share one
  global position array. Lock the union of vertices marked as inter-cluster
  boundaries in any selected cut, plus open boundaries. Every update applies
  through the shared global IDs, so all cuts receive exactly the same position
  for a shared vertex.
- Controls: the predeclared exact-face meshoptimizer cut at 2,286 and 5,290
  faces; the exact-face boundary-preserving QEM fallback at 7,934 faces because
  meshoptimizer failed the frozen topology audit at that budget. Fit each
  eligible control cut independently with the same one-step optimizer and its
  own 32-direction budget. Use 256 candidates and select the first 32 geometry-
  eligible directions, with seeds `20261204`, `20261205`, and `20261206` in
  coarse-to-fine order. Lock any physical open-boundary vertices. Do not score
  an ineligible geometry.
- Reference: the original 10,580-face source OBJ, never the DAG's full-detail
  cut. Render source-reference 640x360 4x MSAA and each candidate/cut through
  Filament at 320x180 4x MSAA followed by fixed 2x FSR1 EASU/RCAS to 640x360.
  Vulkan llvmpipe is the local software renderer; it is not hardware evidence.
- Camera ring: the same frozen 12 poses from the boundary-locked DAG adjoint
  protocol. Train on poses 0–7; reserve the contiguous poses 8–11 for image
  scoring. Never use held-out poses for the gradient, line search, or update
  acceptance.

## One-step update

- Candidate geometry: the shared global MMLG position array. Generate 256
  Rademacher fields with seed `20261203`, set every union-locked global vertex
  to zero, then smooth each field by solving `(I + 4L) d = z` on the free
  vertices, with `L` built from the union of edges across all three cuts. Use
  a Dirichlet-zero condition at locked vertices. Apply one scalar to the entire
  smoothed pool so its largest per-vertex displacement norm is one; do not
  normalize individual directions. Build each control's graph from its own
  edges and apply the same filter and common-pool scaling procedure using that
  control's frozen seed. Apply each direction to every cut through its global
  ID map.
  Use symmetric epsilon bisection over all three cuts with maximum
  displacement `0.001 * source_radius`, minimum epsilon `0.0001 * source_radius`,
  and a 0.20 oriented face-normal ratio floor. Select the first 32 eligible
  directions from this geometry-only pool; fail before rendering if fewer than
  32 qualify.
- For each direction and cut, capture positive and negative postprocess-only
  inputs and actual FSR outputs. At each training pose, sample the CPU FSR1
  gradient at the input midpoint and project onto the centered input secant.
  Average the predicted directional derivatives equally over the three cuts
  and eight training views. Independently record actual Filament finite-
  difference derivatives. The predicted derivatives, not the actual measured
  derivatives, drive the update.
- Directional estimator gate, evaluated on the training set before proposing
  a candidate: every cut and the pooled 32-direction score must have Spearman
  rho >= 0.50, 2,000-resample direction-bootstrap lower bound > 0 (NumPy seed
  `20261202`), and sign agreement >= 70%. Use the same bootstrap procedure and
  seed for every cut and the pooled score. If any test fails, write the receipt
  and stop without producing an optimizer candidate.
- Form the low-rank secant sketch `q = mean(s_k * d_k)` from predicted slopes
  and smoothed directions. Under an unconditioned isotropic probe distribution,
  its covariance is proportional to `(I + 4L)^-2`; apply `p = -(I + 4L) q` to
  obtain a graph-preconditioned descent estimate. Eligibility filtering makes
  this a finite feasible-direction sketch rather than an unbiased gradient;
  keep the directional-fidelity gate and record its limitations. Zero all
  locked components and form one descent step. Limit the maximum per-vertex
  step to 0.002 source radii and total
  displacement from the initial cut to 0.012 source radii. Reject any update
  violating exact locked coordinates, a cut's face count, topology, boundary,
  or the 0.20 oriented-normal floor.
- Try fixed step multipliers `1, 1/2, 1/4, 1/8` in that order. Use only the
  actual 320x180 training inputs and the CPU FSR1 operator against the frozen
  full-source 4x-MSAA reference to choose the first strictly lower training
  loss. If none reduces the loss, record a rejected update and stop. Render the
  chosen shared candidate through actual Filament FSR1 for final scoring.
- Apply the same estimator, smoothing, step limits, and line-search schedule
  independently to every eligible exact-face control cut. Each control gets
  32 directions. This matches the ManyMesh budget of 32 direction vectors
  evaluated on three cuts (96 cut-direction pairs). Record wall time and peak
  memory; do not use unmatched runs as quality evidence.

## Metrics and pass/fail rule

On held-out poses 8–11, report each cut and pooled values for sRGB PSNR, SSIM,
LDR-FLIP at 67 pixels per degree, and silhouette XOR, always against the
original-source 4x-MSAA reference. Define silhouette masks as
`max(R,G,B) > 8/255` for each pixel, matching the repository's existing FSR1
quality screen. Report surface distance and normal agreement from 20,000
samples per direction with seed `20261128`, plus exact
face counts, topology/boundary audit, locked-vertex maximum displacement,
sidecar/geometry bytes, probe and line-search counts, capture/gradient/update
time, and peak RSS. The single asset is the statistical unit; the four views
are correlated and do not support an asset-level confidence interval.

Advance only if the shared candidate updates are accepted, every structural
constraint passes, and at least two of the three cuts beat their strongest
eligible independently updated control by >=0.10 dB PSNR and >=0.0003 lower
mean LDR-FLIP, with no cut worse by more than 0.50 dB PSNR or 0.001 SSIM. The
third cut must be non-regressing within those limits. Any failure closes this
one-step shared-DAG secant-optimizer configuration. A pass earns only a
separately frozen asset-held-out development screen; the 30-model confirmation
pool remains untouched.

## Limits and prior evidence

This is one train asset, one update, a fixed camera ring, and software Vulkan.
The input captures are 8-bit, and the derivative uses measured renderer input
secants. A successful update would not establish a mobile speedup, broad
generalization, user preference, or a novel algorithm. The earlier CPU
multi-cut fit lost to fitted controls under a different, non-FSR objective;
this is a new final-operator configuration, not a reinterpretation of that
negative result. The boundary-locked derivative gate and raw hierarchy/control
data are documented in the
[DAG-cut result](FILAMENT_FSR1_DAG_INTERIOR_ADJOINT_20261128_RESULT.md) and
[multi-cut report](CLUSTER_DAG_MULTICUT_PROJECTIVE_FIT_20261127.md).
