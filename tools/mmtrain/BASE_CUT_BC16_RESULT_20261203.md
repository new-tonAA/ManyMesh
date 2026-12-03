# Exact-face clustered LOD comparison and WASM wrapper audit

The corrected eight-node groups scored **0.914 dB below** the official
meshoptimizer v1.3 level-one cut at identical triangle counts. The paired
95% interval for grouped minus stock was [−1.452, −0.360] dB, and LDR-FLIP
was worse on all eight admitted models. The static quality gate failed.

## Vertex-count correction

The archived BC-15 preparation used `meshopt_simplifier.js` from the
vendored meshoptimizer snapshot. Its JavaScript `simplify` call passed
`vertex_positions.length` as the vertex count, while the float array has
three entries per vertex in these experiments. The native signature takes
the number of vertices and the vertex stride in bytes. The archived BC-15
rendered meshes and scores remain reproducible from their saved outputs.
The solver invocation's batch dependence limits what those data establish
about domain size. [Native API implementation](../../third_party/meshoptimizer/src/simplifier.cpp#L1280) ·
[Vendored JavaScript call](../../third_party/meshoptimizer/js/meshopt_simplifier.js#L140)

On the first `rock_09` attempt, 10 patch requests matched the BC-15 request
positions, indices, and quota exactly. Seven responses differed, including
six with different output triangle indices. The check stopped before any
new view was scored. The corrected run replays historical group-eight OBJ
bytes from the archived BC-6 and BC-15 requests and responses. It creates
an experiment-local copy of the vendored JS module whose two count calls
divide the scalar count by stride. The embedded WASM bytes are unchanged.
Each new request runs in both forward and reverse batch order before being
used to produce the retargeted mesh.

A separate probe reproduced the original forward batch exactly, then
sent the same 57 requests in reverse. After matching requests back to
the forward order, 36 output index arrays and 40 errors had changed.
[Legacy batch replay receipt](base_cut_bc16_legacy_order_audit_20261203.json)

The exposed results include the BC-6 and BC-7 partition controls and the
stock meshes used in BC-11 through BC-15. Comparisons to the BC-7 stock
mesh also inherit its solver limitation. The QEM-only comparisons use a
different solver. Their archived image comparisons still describe the
geometry rendered in each arm.

## Geometry eligibility and budgets

The official demo used v1.3 at `9e1f07b159d3cb777f1c67ed31fc11fd117986f4`.
It was given geometry-only input with no artificial UV or normal splits.
The level-zero export reproduced the full oriented source triangle
multiset on every model. Level one provided the new budget. The four
topology exclusions and their causes are recorded below. Every admitted
pair preserved the original directed source
boundary and manifold component signature. The corrected group solver
matched the stock face count on all eight admitted cases, with 38,704 faces
per arm in total.

| Model | BC-15 faces | Stock level-one faces | Eligibility |
|---|---:|---:|---|
| rock_09 | 6,208 | 6,204 | Matched |
| Ottoman_01 | 2,120 | 2,119 | Boundary or component signature changes |
| moon_rock_03 | 2,798 | 2,796 | Matched |
| moon_rock_06 | 3,460 | 3,460 | Nonmanifold or inconsistently oriented edge |
| food_pears_asian_01 | 6,286 | 6,284 | Matched |
| lemon | 2,006 | 2,004 | Matched |
| drain_cleaner | 2,168 | 2,168 | Matched |
| dustpan | 2,164 | 2,166 | Nonmanifold or inconsistently oriented edge |
| antique_ceramic_vase_01 | 4,704 | 4,704 | Matched |
| bronze_whale_statue | 1,908 | 1,908 | Boundary or component signature changes |
| bull_head | 8,574 | 8,570 | Matched |
| concrete_cat_statue | 5,974 | 5,974 | Matched |

Preparation took a median 4.071 s per admitted asset. This includes both
demo exports, archived mesh replay, two quota-solver passes, and audits.
The unmodified demo's level-one run took a median 0.055 s across the 12
assets, including hierarchy construction and export to captured stdout
and stderr. The two preparation timings cover different workloads.

The independent audit counted and rehashed both native mesh exports for
all 12 models and checked all 837 paired forward/reverse WASM requests.
It recomputed PSNR and LDR-FLIP across 384 scored candidate frames.

## Held-budget image and geometry results

Each pair uses 24 view-distance combinations, the original source mesh as
reference, neutral material, 640×360, native 4× MSAA, and Iris Xe through
WSLg OpenGL/D3D12. The eight models belong to eight distinct source groups.

| Arm | PSNR (dB) ↑ | SSIM ↑ | LDR-FLIP ↓ | Silhouette XOR (% pixels) ↓ |
|---|---:|---:|---:|---:|
| Official clustered meshoptimizer v1.3 | 57.650 | 0.998919 | 0.000739 | 0.05864 |
| Retargeted eight-node groups | 56.736 | 0.998781 | 0.000795 | 0.06390 |

Grouped minus stock LDR-FLIP was +0.0000559 [0.0000206, 0.0000949] and
silhouette XOR was +0.00526 percentage points [0.00053, 0.01129]. Intervals
are percentiles from 20,000 paired bootstrap draws. Mean p95 bidirectional
surface distance was 0.007311 for stock and 0.007323 for grouping in
normalized source units. Mean absolute normal dot was 0.989440 and
0.989065, respectively, at 100,000 samples per direction and model.

| Admitted model | Grouped minus stock PSNR (dB) | LDR-FLIP difference (×10⁻⁶) |
|---|---:|---:|
| rock_09 | −0.108 | +0.74 |
| moon_rock_03 | −0.306 | +35.67 |
| food_pears_asian_01 | −1.874 | +131.50 |
| lemon | −0.856 | +75.99 |
| drain_cleaner | −1.925 | +4.81 |
| antique_ceramic_vase_01 | −1.546 | +146.59 |
| bull_head | −1.044 | +49.36 |
| concrete_cat_statue | +0.346 | +2.41 |

Close this retargeted partition as a static quality candidate. The four
stock topology exclusions have no image ranking. Dynamic cuts, matched
frame time, and the independent confirmation assets remain open.

- [Pre-score protocol](BASE_CUT_BC16_PROTOCOL_20261203.md)
- [Geometry and matching receipt](base_cut_bc16_geometry_20261203.json)
- [Frame and metric receipt](base_cut_bc16_scores_20261203.json)
- [Independent audit](base_cut_bc16_scores_AUDIT_20261203.json)

## Reproduction

Run from the repository root in WSL with the existing metrics environment,
the BC-6 and BC-15 worker archives, and the original renderer captures.
Use the original meshoptimizer v1.3 Linux demo build recorded by BC-15.
The base ManyMesh revision was `8063051ef33948969380ecfb66d21ee7b54b9f52`.

```sh
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
python tools/mmtrain/prepare_clusterlod_exact_faces.py \
  --upstream out/research-baselines/meshoptimizer-v1.3 \
  --demo out/research-baselines/meshoptimizer-v1.3-linux-build/meshoptdemo \
  --ownership out/base-cut-bc2-ownership-20261202/ownership_receipt.json \
  --seams out/base-cut-bc1-seam-preflight-final-20261202/seam_preflight.json \
  --bc6-run out/base-cut-bc6-partition-meshopt-20261203 \
  --bc15-run out/base-cut-bc15-grouped-20261203 \
  --out out/base-cut-bc16-clusterlod-corrected-20261203
python tools/mmtrain/score_clusterlod_exact_faces.py \
  --geometry out/base-cut-bc16-clusterlod-corrected-20261203/geometry_receipt.json \
  --out out/base-cut-bc16-clusterlod-scores-20261203
python tools/mmtrain/audit_clusterlod_exact_faces.py \
  --geometry out/base-cut-bc16-clusterlod-corrected-20261203/geometry_receipt.json \
  --scores out/base-cut-bc16-clusterlod-scores-20261203/score_receipt.json \
  --out out/base-cut-bc16-clusterlod-scores-20261203/score_audit.json
python tools/mmtrain/audit_legacy_meshopt_batch_order.py \
  --archived out/base-cut-bc15-grouped-20261203/rock_09 \
  --out out/base-cut-bc16-legacy-order-audit-20261203
```
